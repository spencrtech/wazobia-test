from django.urls import path

from . import views

urlpatterns = [
    path("overview/", views.GetOverviewView.as_view(), name="overview_get"),
    path(
        "send-staff-creation-email/",
        views.CreateAdminAccessibilityAPIView.as_view(),
        name="staff_creation_email_send",
    ),
    path(
        "verify-email-token/",
        views.VerifyCredentialTokenAPIView.as_view(),
        name="token_email_verify",
    ),
    path(
        "learners-enrollment/",
        views.GetLearnersEnrollmentAPIView.as_view(),
        name="learner_enrollment",
    ),
    path(
        "exam-assesment-overview/",
        views.ExamAssessmentOverviewAPIView.as_view(),
        name="exam_assesment_overview",
    ),
    path(
        "quiz-result-assessment/",
        views.GetQuizResultAssementAPIView.as_view(),
        name="quiz_assessment_overview",
    ),
    path(
        "user-upgrade/<int:id>/",
        views.UserUpgradeAPIView.as_view(),
        name="user-upgrade",
    ),
    path("user-roles/", views.ListUserRolesAPIView.as_view(), name="user_role_list"),
    path(
        "course/overview/<int:pk>/",
        views.CourseOverviewAPIView.as_view(),
        name="course_overview",
    ),
    path(
        "user-update/<uuid:id>/",
        views.UserUpdateAPIView.as_view(),
        name="user_update_a_p",
    ),
]
