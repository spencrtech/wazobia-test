from django.test import TestCase
from wa_courses import constants
from wa_courses.utils import generate_crossword_position as gcp
from functools import partial


class CourseUtilityFunction(TestCase):
    def test_crossword_position_generator(self):
        X_LIMIT = 6
        Y_LIMIT = 6
        LENGTH = 6
        generate_crossword_position = partial(gcp, y_limit=Y_LIMIT, x_limit=X_LIMIT, length=LENGTH)

        # Across test
        across = generate_crossword_position(pos=(0, 0), direction=constants.ACROSS)
        across = list(across)
        self.assertEqual(len(across), LENGTH)
        expected_across = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0)]
        self.assertListEqual(expected_across, sorted(across))

        # Backward Across test
        backward_across = generate_crossword_position(pos=(5, 0), direction=constants.BACKWARD_ACROSS)
        backward_across = list(backward_across)
        self.assertEqual(len(backward_across), LENGTH)
        expected_backward_across = [(5, 0), (4, 0), (3, 0), (2, 0), (1, 0), (0, 0)]
        self.assertListEqual(expected_backward_across, sorted(backward_across, reverse=True))

        # Diagonal Up-Right test
        diagonal_up_right = generate_crossword_position(pos=(0, 5), direction=constants.DIAGONAL_UP_RIGHT)
        diagonal_up_right = list(diagonal_up_right)
        self.assertEqual(len(diagonal_up_right), LENGTH)
        expected_diagonal_up_right = [(5, 0), (4, 1), (3, 2), (2, 3), (1, 4), (0, 5)]
        self.assertListEqual(expected_diagonal_up_right, sorted(diagonal_up_right, reverse=True))

        # Diagonal Up-Left test
        diagonal_up_left = generate_crossword_position(pos=(5, 5), direction=constants.DIAGONAL_UP_LEFT)
        diagonal_up_left = list(diagonal_up_left)
        self.assertEqual(len(diagonal_up_left), LENGTH)
        expected_diagonal_up_left = [(5, 5), (4, 4), (3, 3), (2, 2), (1, 1), (0, 0)]
        self.assertListEqual(expected_diagonal_up_left, sorted(diagonal_up_left, reverse=True))

        # Diagonal Down-Right test
        diagonal_down_right = generate_crossword_position(pos=(0, 0), direction=constants.DIAGONAL_DOWN_RIGHT)
        diagonal_down_right = list(diagonal_down_right)
        self.assertEqual(len(diagonal_down_right), LENGTH)
        expected_diagonal_down_right = [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5)]
        self.assertListEqual(expected_diagonal_down_right, sorted(diagonal_down_right))

        # Diagonal Down-Left test
        diagonal_down_left = generate_crossword_position(pos=(5, 0), direction=constants.DIAGONAL_DOWN_LEFT)
        diagonal_down_left = list(diagonal_down_left)
        self.assertEqual(len(diagonal_down_left), LENGTH)
        expected_diagonal_down_left = [(5, 0), (4, 1), (3, 2), (2, 3), (1, 4), (0, 5)]
        self.assertListEqual(expected_diagonal_down_left, sorted(diagonal_down_left, reverse=True))

        # Up test
        up = generate_crossword_position(pos=(0, 5), direction=constants.UP)
        up = list(up)
        self.assertEqual(len(up), LENGTH)
        expected_up = [(0, 5), (0, 4), (0, 3), (0, 2), (0, 1), (0, 0)]
        self.assertListEqual(expected_up, sorted(up, reverse=True))

        # Down test
        down = generate_crossword_position(pos=(0, 0), direction=constants.DOWN)
        down = list(down)
        self.assertEqual(len(down), LENGTH)
        expected_down = [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5)]
        self.assertListEqual(expected_down, sorted(down))
