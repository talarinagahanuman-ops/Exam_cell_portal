from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.audit.services import log_audit_event
from apps.chatbot.forms import KnowledgeFAQForm
from apps.chatbot.models import ChatConversation, KnowledgeFAQ
from apps.chatbot.rag import reindex_all_documents
from apps.chatbot.services import process_chat_message
from apps.core.permissions import RoleRequiredMixin


class ChatbotPageView(LoginRequiredMixin, View):
    template_name = "chatbot/chat.html"

    def get(self, request):
        conversations = ChatConversation.objects.filter(user=request.user)
        conv_id = request.GET.get("conversation")
        active_conv = None
        if conv_id:
            active_conv = ChatConversation.objects.filter(pk=conv_id, user=request.user).first()
        if active_conv is None:
            active_conv = conversations.first()
        if active_conv is None:
            active_conv = ChatConversation.objects.create(user=request.user)
            conversations = ChatConversation.objects.filter(user=request.user)

        return render(
            request,
            self.template_name,
            {
                "conversations": conversations,
                "active_conversation": active_conv,
                "chat_messages": active_conv.messages.all(),
            },
        )

    def post(self, request):
        conv_id = request.POST.get("conversation_id")
        question = request.POST.get("message", "").strip()
        conv = get_object_or_404(ChatConversation, pk=conv_id, user=request.user)
        if question:
            process_chat_message(request.user, conv, question)
        return redirect(f"{request.path}?conversation={conv.pk}")


class NewConversationView(LoginRequiredMixin, View):
    def post(self, request):
        conv = ChatConversation.objects.create(user=request.user)
        return redirect(f"/chatbot/?conversation={conv.pk}")


class DeleteConversationView(LoginRequiredMixin, View):
    def post(self, request, pk):
        conv = get_object_or_404(ChatConversation, pk=pk, user=request.user)
        conv.delete()
        messages.info(request, "Conversation deleted.")
        return redirect("chatbot:chat")


class ClearHistoryView(LoginRequiredMixin, View):
    def post(self, request):
        ChatConversation.objects.filter(user=request.user).delete()
        messages.info(request, "All chat history cleared.")
        return redirect("chatbot:chat")


class KnowledgeManageView(RoleRequiredMixin, View):
    allowed_roles = ("ADMIN", "STAFF")
    template_name = "chatbot/knowledge_manage.html"

    def get(self, request):
        return render(
            request,
            self.template_name,
            {
                "faqs": KnowledgeFAQ.objects.all(),
                "form": KnowledgeFAQForm(),
            },
        )

    def post(self, request):
        if "reindex" in request.POST:
            count = reindex_all_documents()
            log_audit_event(
                request.user,
                "RAG_REINDEXED",
                None,
                new_value={"chunks_indexed": count},
                request=request,
            )
            messages.success(request, f"Re-indexed {count} document chunks for RAG.")
            return redirect("chatbot:knowledge")

        form = KnowledgeFAQForm(request.POST)
        if form.is_valid():
            faq = form.save()
            log_audit_event(
                request.user,
                "CHATBOT_FAQ_CREATED",
                faq,
                new_value={"question": faq.question},
                request=request,
            )
            messages.success(request, "FAQ knowledge entry added.")
            return redirect("chatbot:knowledge")
        return render(
            request,
            self.template_name,
            {
                "faqs": KnowledgeFAQ.objects.all(),
                "form": form,
            },
        )
