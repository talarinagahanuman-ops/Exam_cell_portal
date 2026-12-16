from pathlib import Path
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.chatbot.rag import index_document
from apps.core.permissions import RoleRequiredMixin
from apps.documents.forms import OfficialDocumentForm
from apps.documents.models import OfficialDocument
from apps.documents.services import extract_text_from_document


class DocumentListView(LoginRequiredMixin, View):
    template_name = "documents/document_list.html"

    def get(self, request):
        q = request.GET.get("q", "").strip()
        category = request.GET.get("category", "")

        qs = OfficialDocument.objects.select_related("uploaded_by")
        if request.user.is_student:
            qs = qs.filter(published_status=OfficialDocument.Status.PUBLISHED)

        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category=category)

        paginator = Paginator(qs, 15)
        return render(
            request,
            self.template_name,
            {
                "page_obj": paginator.get_page(request.GET.get("page")),
                "categories": OfficialDocument.Category.choices,
                "q": q,
                "selected_category": category,
            },
        )


class DocumentDownloadView(LoginRequiredMixin, View):
    def get(self, request, pk):
        doc = get_object_or_404(OfficialDocument, pk=pk)
        if request.user.is_student and doc.published_status != OfficialDocument.Status.PUBLISHED:
            raise PermissionDenied("You are not authorized to access unpublished documents.")

        if not doc.file or not Path(doc.file.path).exists():
            raise Http404("Requested document file was not found.")

        log_audit_event(
            request.user,
            "DOCUMENT_DOWNLOADED",
            doc,
            new_value={"title": doc.title, "version": doc.version},
            request=request,
        )
        return FileResponse(
            open(doc.file.path, "rb"),
            as_attachment=True,
            filename=doc.filename,
        )


class DocumentUploadView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "documents/document_form.html"

    def get(self, request):
        return render(request, self.template_name, {"form": OfficialDocumentForm(), "title": "Upload Official Document"})

    def post(self, request):
        form = OfficialDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.save()
            doc.extracted_text = extract_text_from_document(doc)
            doc.save(update_fields=["extracted_text"])
            index_document(doc)
            log_audit_event(
                request.user,
                "DOCUMENT_UPLOADED",
                doc,
                new_value={"title": doc.title, "version": doc.version, "status": doc.published_status},
                request=request,
            )
            messages.success(request, f"Document '{doc.title}' uploaded and indexed for AI search.")
            return redirect("documents:list")
        return render(request, self.template_name, {"form": form, "title": "Upload Official Document"})


class DocumentUpdateView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "documents/document_form.html"

    def get(self, request, pk):
        doc = get_object_or_404(OfficialDocument, pk=pk)
        return render(
            request,
            self.template_name,
            {"form": OfficialDocumentForm(instance=doc), "title": f"Edit {doc.title}"},
        )

    def post(self, request, pk):
        doc = get_object_or_404(OfficialDocument, pk=pk)
        form = OfficialDocumentForm(request.POST, request.FILES, instance=doc)
        if form.is_valid():
            doc = form.save()
            doc.extracted_text = extract_text_from_document(doc)
            doc.save(update_fields=["extracted_text"])
            index_document(doc)
            log_audit_event(
                request.user,
                "DOCUMENT_UPDATED",
                doc,
                new_value={"title": doc.title, "version": doc.version, "status": doc.published_status},
                request=request,
            )
            messages.success(request, f"Document '{doc.title}' updated and re-indexed.")
            return redirect("documents:list")
        return render(
            request,
            self.template_name,
            {"form": form, "title": f"Edit {doc.title}"},
        )
