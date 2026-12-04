import sys
import tempfile
import unittest
from pathlib import Path

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "pdf-parser"))

from mecseater_pdf import find_exam_date, is_roll_number, parse_pdf


def write_pdf(path, lines):
    document = fitz.open()
    page = document.new_page()
    for line_number, line in enumerate(lines):
        page.insert_text((72, 72 + line_number * 16), line)
    document.save(path)
    document.close()


class KtuPdfRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.pdf_path = Path(self.temp_dir.name) / "ktu-seating.pdf"

    def test_accepts_slash_and_hyphen_dates_and_normalizes_them(self):
        self.assertEqual(find_exam_date("Exam 18/10/2026 Sunday"), "18/10/2026")
        self.assertEqual(find_exam_date("23-11-2026 Monday FN"), "23/11/2026")

    def test_rejects_impossible_dates_with_either_separator(self):
        for value in ("31/02/2026", "31-02-2026"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "Exam date is missing or invalid"):
                    find_exam_date(value)

    def test_accepts_ktu_roll_number_formats_and_legacy_ids(self):
        valid_ids = (
            "MDL23EBE050",
            "CEC23EC012",
            "LMDL23CS198",
            "MDL23CSBS067",
            "MDL22ECWP001",
            "LMDL23EVLSI064",
            "24ME001",
        )
        for value in valid_ids:
            with self.subTest(value=value):
                self.assertTrue(is_roll_number(value))

    def test_rejects_unstructured_roll_number_values(self):
        for value in ("STUDENT123", "MDL23", "MDL23EBE05X", "23-11-2026"):
            with self.subTest(value=value):
                self.assertFalse(is_roll_number(value))

    def test_parses_synthetic_ktu_layout_with_hyphen_date_and_long_ids(self):
        write_pdf(
            self.pdf_path,
            [
                "B.Tech S7 (R,S) Exam Nov 2026 (2019 Scheme)",
                "23-11-2026 Monday FN",
                "Room",
                "107",
                "SL NO",
                "SEAT",
                "KTU ID",
                "NAME",
                "COURSE CODE",
                "1",
                "A01",
                "MDL23EBE050",
                "RIFA NOWRIN K V",
                "EBT401",
                "2",
                "A02",
                "CEC23EC012",
                "AUSTIN ANTONY",
                "ECT401",
                "3",
                "A03",
                "MDL23CSBS067",
                "AFSAL P P",
                "CST401",
                "4",
                "A04",
                "MDL22ECWP001",
                "PAULSON T VARGHESE",
                "EET401",
                "5",
                "A05",
                "LMDL23EVLSI064",
                "SYNTHETIC VLSI STUDENT",
                "EVT401",
            ],
        )

        result = parse_pdf(self.pdf_path)

        self.assertEqual(result["examDate"], "23/11/2026")
        self.assertIsNone(result["slot"])
        self.assertEqual(
            [(row["rollNo"], row["seatNo"], row["roomNo"]) for row in result["records"]],
            [
                ("MDL23EBE050", "A01", "107"),
                ("CEC23EC012", "A02", "107"),
                ("MDL23CSBS067", "A03", "107"),
                ("MDL22ECWP001", "A04", "107"),
                ("LMDL23EVLSI064", "A05", "107"),
            ],
        )


    def test_parses_ktu_layout_with_room_number_on_same_header_line(self):
        write_pdf(
            self.pdf_path,
            [
                "B.Tech S5 (R) Exam Nov 2026 (2024 Scheme)",
                "23-11-2026 Monday AN",
                "ROOM 107",
                "SL",
                "NO",
                "SEAT KTU ID",
                "NAME",
                "COURSE CODE",
                "1",
                "A01",
                "MDL24EBE049",
                "SYNTHETIC STUDENT ONE",
                "PCEBT501",
                "2",
                "A02",
                "LMDL24CSBS067",
                "SYNTHETIC STUDENT TWO",
                "PCCST501",
            ],
        )

        result = parse_pdf(self.pdf_path)

        self.assertEqual(result["examDate"], "23/11/2026")
        self.assertEqual(
            [(row["rollNo"], row["seatNo"], row["roomNo"]) for row in result["records"]],
            [
                ("MDL24EBE049", "A01", "107"),
                ("LMDL24CSBS067", "A02", "107"),
            ],
        )



    def test_supports_common_room_header_variations(self):
        for header_lines, expected_room in (
            (["ROOM 107"], "107"),
            (["ROOM NO. 107"], "107"),
            (["ROOM NUMBER: 107"], "107"),
            (["ROOM", "107"], "107"),
            (["ROOM NO.", "107"], "107"),
        ):
            with self.subTest(header=header_lines):
                write_pdf(
                    self.pdf_path,
                    [
                        "B.Tech S5 Exam Nov 2026",
                        "23-11-2026 Monday AN",
                        *header_lines,
                        "1",
                        "A01",
                        "MDL24EBE049",
                        "SYNTHETIC STUDENT",
                        "PCEBT501",
                    ],
                )
                result = parse_pdf(self.pdf_path)
                self.assertEqual(result["records"][0]["roomNo"], expected_room)

    def test_parses_student_row_when_columns_are_extracted_on_one_line(self):
        write_pdf(
            self.pdf_path,
            [
                "B.Tech S5 Exam Nov 2026",
                "23-11-2026 Monday AN",
                "ROOM NO. 201",
                "1 A01 MDL24EBE049 SYNTHETIC STUDENT PCEBT501",
                "2 A02 LMDL24CSBS067 ANOTHER SYNTHETIC STUDENT PCCST501",
            ],
        )

        result = parse_pdf(self.pdf_path)

        self.assertEqual(
            [(row["rollNo"], row["seatNo"], row["roomNo"]) for row in result["records"]],
            [
                ("MDL24EBE049", "A01", "201"),
                ("LMDL24CSBS067", "A02", "201"),
            ],
        )


    def test_parses_bold_seat_cells_in_their_visual_table_rows(self):
        document = fitz.open()
        page = document.new_page()
        page.insert_text((161, 60), "B.Tech S5 Exam Nov 2026")
        page.insert_text((220, 78), "03-12-2026 Thursday AN")
        page.insert_text((86, 98), "ROOM 201")

        rows = [
            ("1", "A01", "MDL24ME001", "FIRST SYNTHETIC STUDENT", "PBMET504", 132),
            ("2", "A02", "MDL24ME002", "SECOND SYNTHETIC STUDENT", "PBMET504", 150),
        ]
        for number, _seat, roll, name, course, y in rows:
            page.insert_text((67, y), number)
            page.insert_text((134, y), roll)
            page.insert_text((261, y), name)
            page.insert_text((443, y), course)

        # Bold seat cells are written after the other columns in the PDF stream.
        for _number, seat, _roll, _name, _course, y in rows:
            page.insert_text((97, y), seat, fontname="hebo")

        document.save(self.pdf_path)
        document.close()

        result = parse_pdf(self.pdf_path)

        self.assertEqual(
            [(row["rollNo"], row["seatNo"], row["roomNo"]) for row in result["records"]],
            [
                ("MDL24ME001", "A01", "201"),
                ("MDL24ME002", "A02", "201"),
            ],
        )



    def test_keeps_unusual_identifiers_and_duplicate_rows_for_admin_review(self):
        write_pdf(
            self.pdf_path,
            [
                "B.Tech S5 Exam Nov 2026",
                "03-12-2026 Thursday AN",
                "ROOM NO. 201",
                "1",
                "Seat-X",
                "unusual_roll/id_2026",
                "STUDENT ONE",
                "Course-X",
                "2",
                "Seat-X",
                "unusual_roll/id_2026",
                "STUDENT TWO",
                "Course-X",
            ],
        )
        result = parse_pdf(self.pdf_path)
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(result["records"][0]["seatNo"], "Seat-X")
        self.assertEqual(result["records"][0]["rollNo"], "unusual_roll/id_2026")

    def test_bold_room_header_is_extracted_by_position(self):
        document = fitz.open()
        page = document.new_page()
        page.insert_text((72, 55), "03-12-2026 Thursday AN")
        page.insert_text((72, 85), "ROOM")
        page.insert_text((130, 85), "Room-X", fontname="hebo")
        page.insert_text((72, 120), "1")
        page.insert_text((135, 120), "Seat-X")
        page.insert_text((240, 120), "roll/custom-01")
        page.insert_text((360, 120), "BOLD ROOM STUDENT")
        page.insert_text((500, 120), "Course-X")
        document.save(self.pdf_path)
        document.close()
        result = parse_pdf(self.pdf_path)
        self.assertEqual(result["records"][0]["roomNo"], "Room-X")
        self.assertEqual(result["records"][0]["seatNo"], "Seat-X")

if __name__ == "__main__":
    unittest.main()
