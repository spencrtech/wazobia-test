from django.db.models import QuerySet


class CourseAttemptQueryset(QuerySet):
    def passed(self):
        return self.filter(passed=True)

    def failed(self):
        return self.failed(passed=False)

class CourseProgressQuerySet(QuerySet):
    pass