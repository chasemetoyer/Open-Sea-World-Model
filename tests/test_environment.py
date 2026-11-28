from environment import SQUARE, TRIANGLE, get_observation


def test_get_observation(environment, row, column, expected):
    actual = get_observation(environment, row, column)

    print("Expected:", expected)
    print("Actual:", actual)


def main():
    test_get_observation(SQUARE, 3, 3, 1)
    test_get_observation(TRIANGLE, 3, 3, 1)
    test_get_observation(SQUARE, 1, 1, 1)
    test_get_observation(TRIANGLE, 1, 1, 0)
    test_get_observation(SQUARE, 0, 0, 0)
    test_get_observation(TRIANGLE, 0, 0, 0)


if __name__ == "__main__":
    main()