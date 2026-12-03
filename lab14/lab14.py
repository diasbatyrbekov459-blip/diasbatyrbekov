from collections.abc import Callable, Iterable
from dataclasses import dataclass
import csv
import io


@dataclass(frozen=True)
class Course:
    """Объектная модель учебной дисциплины с проверкой инвариантов."""
    course_code: str
    title: str
    credits: int
    prerequisites: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.course_code, str) or not self.course_code.strip():
            raise ValueError("Код дисциплины не задан")
        if self.course_code != self.course_code.strip():
            raise ValueError("Код дисциплины не должен содержать пробелы по краям")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Название дисциплины не задано")
        if type(self.credits) is not int or not (1 <= self.credits <= 15):
            raise ValueError("Количество кредитов должно быть целым от 1 до 15")
        if not isinstance(self.prerequisites, tuple):
            raise ValueError("Пререквизиты должны храниться в tuple")
        if any(not isinstance(p, str) or not p.strip() for p in self.prerequisites):
            raise ValueError("Код пререквизита не может быть пустым")
        if self.course_code in self.prerequisites:
            raise ValueError("Дисциплина не может быть пререквизитом самой себя")
        if len(set(self.prerequisites)) != len(self.prerequisites):
            raise ValueError("Пререквизиты не должны дублироваться")


# Тип политики нагрузки: (уже_набранные_кредиты, кредиты_нового_курса) -> (разрешено, причина_отказа)
LoadPolicy = Callable[[int, int], tuple[bool, str]]


def standard_load_policy(current_credits: int, course_credits: int, max_credits: int = 15) -> tuple[bool, str]:
    """Стандартная политика нагрузки: не более max_credits (по умолчанию 15) за семестр."""
    if current_credits + course_credits <= max_credits:
        return True, ""
    return False, f"превышен стандартный лимит кредитов ({current_credits + course_credits} > {max_credits})"


def extended_load_policy(current_credits: int, course_credits: int, max_credits: int = 21) -> tuple[bool, str]:
    """Расширенная политика нагрузки (повышенный лимит кредитов)."""
    if current_credits + course_credits <= max_credits:
        return True, ""
    return False, f"превышен расширенный лимит кредитов ({current_credits + course_credits} > {max_credits})"


def find_dependency_cycles(catalog: Iterable[Course]) -> tuple[tuple[str, ...], ...]:
    """
    Повышенная сложность: чистая функция поиска циклов в графе пререквизитов.
    Возвращает кортеж найденных циклов (каждый цикл представлен кортежем кодов курсов).
    """
    graph: dict[str, tuple[str, ...]] = {}
    for course in catalog:
        if course.course_code in graph:
            raise ValueError(f"Повторяющийся код дисциплины: {course.course_code}")
        graph[course.course_code] = course.prerequisites

    state: dict[str, int] = {}  # 0/отсутствует - не посещён, 1 - в стеке, 2 - обработан
    stack: list[str] = []
    cycles: list[tuple[str, ...]] = []

    def dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for prereq in graph.get(node, ()):
            if prereq not in graph:
                continue
            if state.get(prereq, 0) == 1:
                idx = stack.index(prereq)
                cycles.append(tuple(stack[idx:] + [prereq]))
            elif state.get(prereq, 0) == 0:
                dfs(prereq)
        stack.pop()
        state[node] = 2

    for code in graph:
        if state.get(code, 0) == 0:
            dfs(code)

    return tuple(cycles)


def check_prerequisites(course: Course, completed_courses: frozenset[str], catalog_codes: frozenset[str]) -> tuple[str, ...]:
    """Чистая функция проверки условий допуска по пререквизитам. Возвращает кортеж причин отказа."""
    reasons: list[str] = []
    for prereq in course.prerequisites:
        if prereq not in catalog_codes:
            reasons.append(f"неизвестный пререквизит {prereq}")
        elif prereq not in completed_courses:
            reasons.append(f"не освоен пререквизит {prereq}")
    return tuple(reasons)


def select_courses(
    catalog: Iterable[Course],
    completed: Iterable[str],
    desired_codes: Iterable[str],
    load_policy: LoadPolicy = standard_load_policy,
) -> tuple[tuple[Course, ...], tuple[tuple[str, tuple[str, ...]], ...]]:
    """
    Чистое функциональное ядро отбора учебных дисциплин.
    Возвращает:
      1) кортеж одобренных объектов Course;
      2) кортеж отказов вида (код_курса, (причина_1, причина_2, ...)).
    """
    catalog_map: dict[str, Course] = {}
    for course in catalog:
        if course.course_code in catalog_map:
            raise ValueError(f"Повторяющийся код дисциплины в каталоге: {course.course_code}")
        catalog_map[course.course_code] = course

    cycles = find_dependency_cycles(catalog_map.values())
    if cycles:
        raise ValueError(f"Обнаружен цикл зависимостей пререквизитов: {' -> '.join(cycles[0])}")

    completed_set = frozenset(code.strip() for code in completed if code.strip())
    catalog_codes = frozenset(catalog_map.keys())

    approved: list[Course] = []
    rejected: list[tuple[str, tuple[str, ...]]] = []
    seen_desired: set[str] = set()
    accumulated_credits = 0

    for raw_code in desired_codes:
        code = raw_code.strip()
        if not code:
            raise ValueError("Пустой код дисциплины в списке выбора")
        if code in seen_desired:
            raise ValueError(f"Повторяющаяся заявка на дисциплину: {code}")
        seen_desired.add(code)

        if code not in catalog_map:
            rejected.append((code, ("дисциплина отсутствует в каталоге",)))
            continue

        course = catalog_map[code]
        reasons: list[str] = []

        if code in completed_set:
            reasons.append("дисциплина уже освоена ранее")

        reasons.extend(check_prerequisites(course, completed_set, catalog_codes))

        allowed_by_load, load_reason = load_policy(accumulated_credits, course.credits)
        if not allowed_by_load:
            reasons.append(load_reason)

        if reasons:
            rejected.append((code, tuple(reasons)))
        else:
            approved.append(course)
            accumulated_credits += course.credits

    return tuple(approved), tuple(rejected)


def parse_catalog_csv(text: str) -> tuple[Course, ...]:
    """Преобразование и валидация CSV-каталога дисциплин."""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ["course_code", "title", "credits", "prerequisites"]:
        raise ValueError("Неверный заголовок CSV")

    courses: list[Course] = []
    for line_num, row in enumerate(reader, start=2):
        try:
            if None in row or any(val is None for val in row.values()):
                raise ValueError("Неверное число полей")
            raw_prereqs = row["prerequisites"].strip()
            prereqs = tuple(p.strip() for p in raw_prereqs.split(";") if p.strip()) if raw_prereqs else ()
            courses.append(
                Course(
                    course_code=row["course_code"].strip(),
                    title=row["title"].strip(),
                    credits=int(row["credits"].strip()),
                    prerequisites=prereqs,
                )
            )
        except ValueError as err:
            raise ValueError(f"Строка {line_num}: {err}") from err
    return tuple(courses)


def expect_error(action: Callable[[], object]) -> None:
    try:
        action()
    except ValueError:
        return
    raise AssertionError("Ожидалось исключение ValueError")


def run_tests() -> None:
    math1 = Course("MATH101", "Математический анализ I", 5, ())
    prog1 = Course("CS101", "Основы программирования", 5, ())
    alg = Course("CS201", "Алгоритмы и структуры данных", 6, ("CS101", "MATH101"))
    db = Course("IS202", "Базы данных", 5, ("CS101",))
    ai = Course("CS301", "Машинное обучение", 6, ("CS201",))

    catalog = (math1, prog1, alg, db, ai)

    # 1. Пустой список желаемых дисциплин
    assert select_courses(catalog, ("MATH101",), ()) == ((), ())

    # 2. Успешный отбор при выполненных пререквизитах
    approved, rejected = select_courses(catalog, ("MATH101", "CS101"), ("CS201", "IS202"))
    assert approved == (alg, db)
    assert rejected == ()

    # 3. Отказ из-за невыполненных пререквизитов
    approved, rejected = select_courses(catalog, ("CS101",), ("CS201", "CS301"))
    assert approved == ()
    assert rejected == (
        ("CS201", ("не освоен пререквизит MATH101",)),
        ("CS301", ("не освоен пререквизит CS201",)),
    )

    # 4. Отказ по уже освоенной дисциплине и отсутствующей в каталоге
    approved, rejected = select_courses(catalog, ("MATH101",), ("MATH101", "UNKNOWN99"))
    assert approved == ()
    assert rejected == (
        ("MATH101", ("дисциплина уже освоена ранее",)),
        ("UNKNOWN99", ("дисциплина отсутствует в каталоге",)),
    )

    # 5. Сравнение двух заменяемых политик нагрузки без изменения модели и ядра
    completed_all_base = ("MATH101", "CS101", "CS201")
    desired_heavy = ("IS202", "CS301", "CS101")  # 5 + 6 + 5 (последний отсеется по освоению, проверим 3 новых курса)
    extra = Course("IS205", "Веб-разработка", 6, ("CS101",))
    catalog_ext = catalog + (extra,)

    app_std, rej_std = select_courses(catalog_ext, completed_all_base, ("IS202", "CS301", "IS205"), standard_load_policy)
    assert app_std == (db, ai)  # 5 + 6 = 11 <= 15, третий (11 + 6 = 17 > 15) отклонен
    assert rej_std == (("IS205", ("превышен стандартный лимит кредитов (17 > 15)",)),)

    app_ext, rej_ext = select_courses(catalog_ext, completed_all_base, ("IS202", "CS301", "IS205"), extended_load_policy)
    assert app_ext == (db, ai, extra)  # 5 + 6 + 6 = 17 <= 21
    assert rej_ext == ()

    # 6. Детерминированность и неизменность входных данных
    snapshot = tuple(catalog)
    res1 = select_courses(catalog, ("MATH101", "CS101"), ("CS201", "IS202"))
    res2 = select_courses(catalog, ("MATH101", "CS101"), ("CS201", "IS202"))
    assert res1 == res2
    assert catalog == snapshot

    # 7. Повышенная сложность: обнаружение цикла зависимостей
    c1 = Course("A1", "Курс А", 4, ("B1",))
    c2 = Course("B1", "Курс Б", 4, ("A1",))
    assert find_dependency_cycles((c1, c2)) == (("A1", "B1", "A1"),)
    expect_error(lambda: select_courses((c1, c2), (), ("A1",)))

    # 8. Проверка инвариантов модели Course и валидации CSV
    expect_error(lambda: Course("", "Без кода", 4))
    expect_error(lambda: Course("CS105", "Плохие кредиты", 0))
    expect_error(lambda: Course("CS105", "Сам на себя", 4, ("CS105",)))
    expect_error(lambda: select_courses((math1, math1), (), ("MATH101",)))
    expect_error(lambda: parse_catalog_csv("code,title,credits\nCS1,Test,3"))


def main() -> None:
    run_tests()

    csv_text = (
        "course_code,title,credits,prerequisites\n"
        "MATH101,Математический анализ I,5,\n"
        "CS101,Основы программирования,5,\n"
        "CS201,Алгоритмы и структуры данных,6,CS101;MATH101\n"
        "IS202,Базы данных,5,CS101\n"
        "IS205,Проектирование ИС,6,IS202\n"
        "CS301,Машинное обучение,6,CS201;MATH101\n"
    )

    try:
        catalog = parse_catalog_csv(csv_text)
        completed = ("MATH101", "CS101")
        desired = ("CS201", "IS202", "IS205", "CS301")

        print("=== Стандартная политика нагрузки (до 15 кредитов) ===")
        approved, rejected = select_courses(catalog, completed, desired, standard_load_policy)
        for c in approved:
            print(f"[ДОПУЩЕН] {c.course_code} — {c.title} ({c.credits} кр.)")
        for code, reasons in rejected:
            print(f"[ОТКАЗ]   {code}: {'; '.join(reasons)}")

        print("\n=== Расширенная политика нагрузки (до 21 кредита) ===")
        approved_ext, rejected_ext = select_courses(catalog, completed, desired, extended_load_policy)
        for c in approved_ext:
            print(f"[ДОПУЩЕН] {c.course_code} — {c.title} ({c.credits} кр.)")
        for code, reasons in rejected_ext:
            print(f"[ОТКАЗ]   {code}: {'; '.join(reasons)}")

    except ValueError as error:
        print("Ошибка данных:", error)


if __name__ == "__main__":
    main()