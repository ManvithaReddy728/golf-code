from __future__ import annotations

from sqlmodel import Session, select

from app.core.db import engine
from app.core.security import hash_password
from app.models import Problem, TestCase, User


def seed_if_empty() -> None:
    with Session(engine) as db:
        has_user = db.exec(select(User)).first()
        if not has_user:
            admin = User(username="admin", password_hash=hash_password("admin"), is_admin=True)
            db.add(admin)
            db.commit()

        has_problem = db.exec(select(Problem)).first()
        if has_problem:
            return

        problems = []

        # 1) FizzBuzz
        p = Problem(
            title="FizzBuzz",
            description_md=(
                "Read an integer **n** and print numbers 1..n, but replace multiples of 3 with `Fizz`, "
                "multiples of 5 with `Buzz`, and multiples of 15 with `FizzBuzz`.\n\n"
                "Input: `n` (single integer)\n\nOutput: one item per line."
            ),
            sample_input="15\n",
            sample_output="1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz\n",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add_all(
            [
                TestCase(problem_id=p.id, input_data="1\n", expected_output="1\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="5\n", expected_output="1\n2\nFizz\n4\nBuzz\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="16\n", expected_output=p.sample_output + "16\n", is_hidden=True),
            ]
        )
        problems.append(p)

        # 2) Reverse String
        p = Problem(
            title="Reverse String",
            description_md="Read a line and output it reversed (excluding the trailing newline).",
            sample_input="hello\n",
            sample_output="olleh\n",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add_all(
            [
                TestCase(problem_id=p.id, input_data="a\n", expected_output="a\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="racecar\n", expected_output="racecar\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="Hello, world!\n", expected_output="!dlrow ,olleH\n", is_hidden=True),
            ]
        )
        problems.append(p)

        # 3) Palindrome Check
        p = Problem(
            title="Palindrome Check",
            description_md="Read a line and output `YES` if it is a palindrome, else `NO`.",
            sample_input="abba\n",
            sample_output="YES\n",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add_all(
            [
                TestCase(problem_id=p.id, input_data="abba\n", expected_output="YES\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="abc\n", expected_output="NO\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="a\n", expected_output="YES\n", is_hidden=True),
            ]
        )
        problems.append(p)

        # 4) Count Primes
        p = Problem(
            title="Count Primes",
            description_md="Read integer **n** and output the count of primes in [1..n].",
            sample_input="10\n",
            sample_output="4\n",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add_all(
            [
                TestCase(problem_id=p.id, input_data="1\n", expected_output="0\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="2\n", expected_output="1\n", is_hidden=True),
                TestCase(problem_id=p.id, input_data="100\n", expected_output="25\n", is_hidden=True),
            ]
        )
        problems.append(p)

        # 5) Matrix Rotation (90° clockwise)
        p = Problem(
            title="Matrix Rotation",
            description_md=(
                "Read integers r c then r lines of c space-separated integers. "
                "Output the matrix rotated 90 degrees clockwise."
            ),
            sample_input="2 3\n1 2 3\n4 5 6\n",
            sample_output="4 1\n5 2\n6 3\n",
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        db.add_all(
            [
                TestCase(problem_id=p.id, input_data="1 1\n7\n", expected_output="7\n", is_hidden=True),
                TestCase(
                    problem_id=p.id,
                    input_data="3 2\n1 2\n3 4\n5 6\n",
                    expected_output="5 3 1\n6 4 2\n",
                    is_hidden=True,
                ),
            ]
        )

        db.commit()

