from django.contrib import admin

from . import models

# Register your models here.

admin.site.register(models.Course)
admin.site.register(models.CourseComment)
admin.site.register(models.Module)
admin.site.register(models.CourseRating)
admin.site.register(models.Quiz)
admin.site.register(models.QuickFireQuestion)
admin.site.register(models.QuizQuickFire)
admin.site.register(models.CourseExam)
admin.site.register(models.CourseExamQuestion)
admin.site.register(models.CourseExamQuestionAnswer)
admin.site.register(models.CourseProgress)
admin.site.register(models.StudentAssessment)
admin.site.register(models.ModuleContent)
admin.site.register(models.ModuleContentProgress)
admin.site.register(models.CourseExamQuestionOption)
admin.site.register(models.QuickFireQuestionAttempt)
admin.site.register(models.CourseExamQuestionAttempt)
admin.site.register(models.CourseRegistration)
admin.site.register(models.CourseCategory)
