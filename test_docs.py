import unittest
from unittest.mock import patch

from assistant import answer, notes, read_rows, sources


class TestDocs(unittest.TestCase):
    def test_questions(self):
        questions = read_rows("questions.txt")
        self.assertEqual(len(questions), 20)
        self.assertEqual(len({q["question"] for q in questions}), 20)
        self.assertTrue(all(q["source"] in {n["id"] for n in notes} | {"NONE"} for q in questions))
        self.assertTrue(all(n["id"][0] in sources for n in notes))

    def test_known(self):
        result = answer("What feed resistance does the patch example use?")
        self.assertIn("50 ohm", result["answer"])
        self.assertEqual(result["source"], "P01")

    @patch("assistant.chat")
    def test_unknown(self, mock):
        self.assertEqual(answer("Who won the chess tournament?", True)["source"], "NONE")
        mock.assert_not_called()

    @patch("assistant.chat")
    def test_citation(self, mock):
        mock.return_value = {"content": "50 ohm"}
        result = answer("patch feed resistance", True)
        self.assertEqual(result["url"], sources["P"][1])
        self.assertIn("50 ohm", mock.call_args.args[0][-1]["content"])

    def test_accidental_match(self):
        question = "How do I file a German income tax return?"
        self.assertEqual(answer(question, guard=False)["source"], "N02")
        self.assertEqual(answer(question)["source"], "NONE")
