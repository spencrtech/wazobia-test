#! ./virenv/bin/python

import factory
from faker import Faker
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "wa_gateway.settings")
django.setup()
from django.contrib.auth import get_user_model  # noqa

# Initialize a single Faker instance
fake = Faker()


class StudentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()

    password = factory.PostGenerationMethodCall("set_password", "student password")
    first_name = factory.LazyAttribute(lambda _: fake.first_name())
    last_name = factory.LazyAttribute(lambda _: fake.last_name())
    address = factory.LazyAttribute(lambda _: fake.address())
    email = factory.LazyAttribute(lambda o: f"{o.first_name}.{o.last_name}@yopmail.com".lower())
    date_of_birth = factory.LazyAttribute(lambda _: fake.date_of_birth())
    country = factory.LazyAttribute(lambda _: fake.country())
    phone_number = factory.LazyAttribute(lambda _: fake.phone_number())
    role = "student"
    is_admin = False
    is_staff = False
    is_superuser = False
    is_student = True
    is_active = True


class AdminFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()

    password = factory.PostGenerationMethodCall("set_password", "admin password")
    first_name = factory.LazyAttribute(lambda _: fake.first_name())
    last_name = factory.LazyAttribute(lambda _: fake.last_name())
    address = factory.LazyAttribute(lambda _: fake.address())
    email = factory.LazyAttribute(lambda o: f"{o.first_name}.{o.last_name}@yopmail.com".lower())
    date_of_birth = factory.LazyAttribute(lambda _: fake.date_of_birth())
    country = factory.LazyAttribute(lambda _: fake.country())
    phone_number = factory.LazyAttribute(lambda _: fake.phone_number())
    role = "admin"
    is_admin = True
    is_staff = True
    is_superuser = False
    is_student = False
    is_active = True


class SuperUserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = get_user_model()

    password = factory.PostGenerationMethodCall("set_password", "admin password")
    first_name = factory.LazyAttribute(lambda _: fake.first_name())
    last_name = factory.LazyAttribute(lambda _: fake.last_name())
    email = factory.LazyAttribute(lambda o: f"{o.first_name}.{o.last_name}@yopmail.com".lower())
    address = factory.LazyAttribute(lambda _: fake.address())
    date_of_birth = factory.LazyAttribute(lambda _: fake.date_of_birth())
    country = factory.LazyAttribute(lambda _: fake.country())
    phone_number = factory.LazyAttribute(lambda _: fake.phone_number())
    role = "admin"
    is_admin = True
    is_staff = True
    is_superuser = True
    is_student = False
    is_active = True


from wa_courses.models import (  # noqa
    Course,
    Module,
    ModuleContent,
)  # noqa


class ModuleContentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ModuleContent

    # id = factory.Sequence(lambda n: n)
    image_content = factory.Faker("image_url")
    order = factory.Sequence(lambda n: n + 1)
    video = factory.Faker("url")
    text = factory.Faker("paragraphs", nb=20)
    module = factory.SubFactory("gen_faker.ModuleFactory")  # Reference to ModuleFactory


class ModuleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Module

    # id = factory.Sequence(lambda n: n)
    title = factory.Faker("name")
    course = factory.SubFactory("gen_faker.CourseFactory")  # Reference to CourseFactory

    # Generate multiple contents per module
    contents = factory.RelatedFactoryList(ModuleContentFactory, "module", size=10)


class CourseFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Course

    # id = factory.Sequence(lambda n: n)
    name = factory.Faker("name")
    description = factory.Faker("text")
    code = factory.Faker("ean", length=8)  # Generates a random code, adjust as needed
    course_type = "VIDEO_TEXT_BASED"
    image = factory.Faker("image_url")
    created_at = factory.Faker("date_time_this_decade")
    updated_at = factory.Faker("date_time_this_decade")
    is_available = False

    # Generate multiple modules per course
    modules = factory.RelatedFactoryList(ModuleFactory, "course", size=5)


import random  # noqa


CourseFactory.create_batch(50)

# Creating batch of admin and student users
SuperUserFactory.create_batch(10)
AdminFactory.create_batch(50)
StudentFactory.create_batch(1000)
