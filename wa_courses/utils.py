import os
from typing import List
from django.core.files import File  # noqa
from wa_courses.models import ModuleContent, Course
from wa_courses import constants, models

from django.conf import settings

try:
    import fitz  # PyMuPDF
except ImportError:
    raise Exception("pymupdf not installed")
from datetime import datetime as dt


import random


def group_local_0():
    img_str = [
        "lizard-8796682_qnxxon",
        "trees-9120346_wjkfqu",
        "autumn-7554430_h2ndoy",
        "leaves-6729056_lasl25",
    ]

    # img_byte = [File(open(f, "rb")) for f in img_str]
    # ff = Course.objects.first()
    for mc in Course.objects.all():
        if not (mc.image and mc.image.name and mc.image.name.endswith("jpg")):
            try:
                print(mc.image)
                mc.image.name = f"modules_content/{random.choice(img_str)}.jpg"  # random.choice(img_str)
                mc.save()
            except Exception:
                print("ERROR")
            mc.refresh_from_db()
            print(mc.image)

    # for ib in img_byte:
    #     ib.file.close()


def group_local():
    vid_str = [
        "21985-323496013_kuhty8",
        "49981-459802291_ihrcr2",
        "84574-586228759_njhuyd",
        "173530-849610807_t3lo5i",
        "186714-878826932_iaxbds",
        "202753-918944243_dmvyqp",
        "214404_r181v5",
        "223551_dact85",
    ]

    # vid_byte = [File(open(f, "rb")) for f in vid_str]
    for mc in ModuleContent.objects.all():
        if not (mc.video and mc.video.name and mc.video.name.endswith("mp4")) or (
            mc.video and mc.video.name and "http" in mc.video.name
        ):
            mc.video.name = f"modules_video_content/{random.choice(vid_str)}.mp4"  # random.choice(vid_str)
            try:
                mc.save()
            except Exception:
                print("ERROR")
            mc.refresh_from_db()
            print(mc.video.name, mc)

    # for ib in vid_byte:
    #     ib.file.close()


def get_lazy_auth_user_serializers(*args, **kwargs):
    from wa_auth import serializers

    return serializers.UserSerializer(*args, **kwargs)


def score_percentage(passed_count, total_count):
    """Calculate score based on passed_count and return the percentage"""
    return (passed_count / total_count) * 100


date = dt.now().strftime("%B %d, %Y")


def replace_certificate(
    filename: str = "WAZOBIA ACADEMY CERTIFICATE TEMPLATE BLANK.pdf",
    name: str = "Test Wazobia Student",
    award_title: str = "Introduction To Music",
    program_desc: str = ("Wazobia Academy Spark Program 3.0, "),
    text_before_date: str = ("Issued on %s" % (date)),
    m_name: str = "sdfghjk",
):
    BASE_DIR = os.path.join(settings.BASE_DIR, filename)
    print(BASE_DIR)
    # Define positions for text and their bounding boxes
    name_position = (
        260.9798889160156,
        249.555908203125,
        505.99896240234375,
        275.5959167480469,
    )
    award_title_position = (
        241.55630493164062,
        311.5975036621094,
        555.9681396484375,
        337.63751220703125,
    )
    program_desc_position = (
        118.02999877929688,
        340.5670166015625,
        658.5249633789062,
        358.5670166015625,
    )

    # Open the PDF
    doc = fitz.open(filename)
    page = doc.load_page(0)  # Access the first page

    # Define rectangles for redaction
    program_desc_rect = fitz.Rect(*program_desc_position)

    page.add_redact_annot(program_desc_rect)

    page.draw_rect(program_desc_rect, color=(1, 1, 1), fill=(1, 1, 1))
    # Apply the redactions (this will actually remove the text)
    page.apply_redactions()

    # Overlay new text using bold font directly with corner positions
    fnt = "Helvetica-Bold"
    page.insert_text(
        (name_position[0], name_position[-1]),
        name,
        fontsize=20,
        fontname=fnt,
        color=(0, 0, 0),
    )
    page.insert_text(
        (award_title_position[0], award_title_position[-1]),
        award_title,
        fontsize=24,
        fontname=fnt,
        color=(0, 0, 0),
    )
    # # Combine both program name and text before date in a single line
    page.insert_text(
        (program_desc_position[0], program_desc_position[-1]),
        "On the ",
        fontsize=16,
        color=(0, 0, 0),
    )
    page.insert_text(
        (program_desc_position[0] + 55, program_desc_position[-1]),
        f"{program_desc}",
        fontsize=16,
        fontname=fnt,
        color=(0, 0, 0),
    )
    page.insert_text(
        (program_desc_position[0] + 355, program_desc_position[-1]),
        f"{text_before_date}",
        fontsize=16,
        color=(0, 0, 0),
    )

    return doc


# doc = replace_certificate()


def generate_box_with_item(item, is_part=False):
    # Determine the width of the box
    box_width = max(len(item) + 2, 6)  # Ensure a minimum width of 6
    item_padding = (box_width - len(item)) // 2  # Calculate padding for centering

    # Build the box
    if is_part:
        placeholder = (
            f"{'-' * (box_width - 1)}+\n"
            f"{' ' * int(item_padding / 2)}{item}{' ' * int(item_padding / 2)}|\n"
            f"{'-' * (box_width - 1)}+"
        )
    else:
        placeholder = (
            f"+{'-' * (box_width - 2)}+\n"
            f"|{' ' * int(item_padding / 2)}{item}{' ' * int(item_padding / 2)}|\n"
            f"+{'-' * (box_width - 2)}+"
        )

    return placeholder


def generate_box_with_items(items, is_part=False, take_off_cap=False):
    cap = ""
    row = ""
    content = ""
    foot = ""
    count = 0
    for item in items:
        box_width = max(len(item) + 2, 6)  # Ensure a minimum width of 6
        item_padding = box_width - len(item)
        if count == 0:
            row += f"{' ' * int(item_padding - 2)}{count}{' ' * int(item_padding - 3)}"
            cap += f"+{'-' * (box_width - 1)}+"
            content += (
                f"|{' ' * int(item_padding / 2)}{item}{' ' * int(item_padding / 2)}|"
            )
            foot += f"+{'-' * (box_width - 1)}+"
        else:
            row += f"{' ' * int(item_padding - 2)}{count}{' ' * int(item_padding - 3)}"
            cap += f"{'-' * (box_width - 1)}+"
            content += (
                f"{' ' * int(item_padding / 2)}{item}{' ' * int(item_padding / 2)}|"
            )
            foot += f"{'-' * (box_width - 1)}+"
        count += 1
    if take_off_cap:
        data = content + "\n" + foot
    else:
        data = row + "\n" + cap + "\n" + content + "\n" + foot
    return data


def build_item_box(items: List[List] = [["A", "B"], ["C", "D"], "EF", ["O", "I"]]):
    racket = ""
    for item in items:
        racket += generate_box_with_items(item) + "\n"
    return racket.strip("\n")


def generate_crossword_position(
    pos: tuple[int, int] | List[int] = (0, 0),
    length=5,
    x_limit=19,
    y_limit=19,
    direction=constants.ACROSS,
):
    """
    Generates Crossword Positions Based On the Passed in Data
    param: pos (x, y)
    """
    if (direction, direction) not in constants.MODEL_CROSSWORD_DIRECTIONS:
        raise TypeError("Invalid Direction Given.")
    if type(pos) not in [tuple, list] or len(pos) != 2:
        raise ValueError("pos must be type tuple and length must be two")
    if direction is constants.DOWN:
        return ((pos[0], pos[1] + i) for i in range(length) if pos[1] + i < y_limit)
    elif direction is constants.UP:
        return ((pos[0], pos[1] - i) for i in range(length) if pos[1] - i >= 0)
    elif direction is constants.BACKWARD_ACROSS:
        return ((pos[0] - i, pos[1]) for i in range(length) if pos[0] - i >= 0)
    elif direction is constants.ACROSS:
        return ((pos[0] + i, pos[1]) for i in range(length) if (pos[0] + i) < x_limit)
    elif direction is constants.DIAGONAL_UP_LEFT:
        return (
            (
                (pos[0] - i if not pos[0] - i < 0 else 0),
                (pos[1] - i if not pos[1] - i < 0 else 0),
            )
            for i in range(length)
            if not pos[0] - i < 0 and not pos[1] - i < 0
        )
    elif direction is constants.DIAGONAL_DOWN_LEFT:
        return (
            (
                (pos[0] - i if not pos[0] - i < 0 else 0),
                (pos[1] + i if not pos[1] + i >= y_limit else y_limit - 1),
            )
            for i in range(length)
            if not pos[0] - i < 0 and not pos[1] + i >= y_limit
        )
    elif direction is constants.DIAGONAL_UP_RIGHT:
        return (
            (
                (pos[0] + i if not pos[0] + i >= x_limit else x_limit - 1),
                (pos[1] - i if not pos[1] - i < 0 else 0),
            )
            for i in range(length)
            if not pos[0] + i >= x_limit and not pos[1] - i < 0
        )
    else:  # constants is DIAGONAL_DOWN_RIGHT
        return (
            (
                (pos[0] + i if not pos[0] + i >= x_limit else x_limit - 1),
                (pos[1] + i if not pos[1] + i >= y_limit else y_limit - 1),
            )
            for i in range(length)
            if not pos[0] + i >= x_limit and not pos[1] + i >= y_limit
        )


def get_quiz_attempt(quiz: "models.Quiz", student):
    if quiz.classification == constants.MEMORY_MATCH:
        attempt = quiz.memory_match_attempts.filter(student=student)
    elif quiz.classification == constants.QUICK_FIRE:
        attempt = quiz.quick_fire_attempts.filter(student=student)
    elif quiz.classification == constants.JIGSAW_PUZZLE:
        attempt = quiz.jigsaw_attempts.filter(student=student)
    else:
        attempt = quiz.crossword_attempts.filter(student=student)
    return attempt


def quiz_result_overview(attempts):
    pass


def get_attempts_passed_or_failed_count(*q, **filters):
    memory_match = models.QMemoryMatchAttempt.objects.filter(*q, **filters)
    quick_fires_template = (
        models.QuickFireQuestionTemplateAttempt.group_student_by_quick_fire(
            *q, **filters
        )
    )
    jigsaw_template = models.JigsawPuzzleAttemptTemplate.group_student_by_jigsaw(
        *q, **filters
    )
    crossword_template = (
        models.QuizCrosswordPuzzleAttemptTemplate.group_student_by_crossword(
            *q, **filters
        )
    )
    data = {
        "passed": (
            quick_fires_template.filter(exceed_quiz_score=True).count()
            + memory_match.filter(exceed_quiz_score=True).count()
            + jigsaw_template.filter(exceed_quiz_score=True).count()
            + crossword_template.filter(exceed_quiz_score=True).count()
        ),
        "failed": (
            quick_fires_template.filter(exceed_quiz_score=False).count()
            + memory_match.filter(exceed_quiz_score=False).count()
            + jigsaw_template.filter(exceed_quiz_score=False).count()
            + crossword_template.filter(exceed_quiz_score=False).count()
        ),
    }
    return data


def get_quizzes_attempts_overview(*q, **filters):
    return []


def delete_cloudinary_images_field(instance, resource_type, *fieldnames: str):
    import cloudinary.uploader

    for fieldname in fieldnames:
        if hasattr(instance, fieldname):
            try:
                cloudinary.uploader.destroy(
                    getattr(instance, fieldname).name, resource_type=resource_type
                )
            except Exception as e:
                pass


def delete_s3_files_field(instance, *fieldnames: str):
    """
    Deletes files from S3 for the given model instance and field names.
    Assumes fields are FileField or ImageField backed by django-storages with S3.
    """
    for fieldname in fieldnames:
        if hasattr(instance, fieldname):
            file_field = getattr(instance, fieldname)
            if file_field and hasattr(file_field, "delete"):
                try:
                    file_field.delete(save=False)
                except Exception:
                    pass
