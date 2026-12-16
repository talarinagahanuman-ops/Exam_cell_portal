from django.urls import path
from apps.chatbot import views

app_name = "chatbot"

urlpatterns = [
    path("", views.ChatbotPageView.as_view(), name="chat"),
    path("new/", views.NewConversationView.as_view(), name="new"),
    path("<int:pk>/delete/", views.DeleteConversationView.as_view(), name="delete"),
    path("clear/", views.ClearHistoryView.as_view(), name="clear"),
    path("knowledge/", views.KnowledgeManageView.as_view(), name="knowledge"),
]
