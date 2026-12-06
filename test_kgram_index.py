import itertools
import re
import unittest

from kgram_index import KGramIndex, edit_distance, expand, jaccard, kgrams, spelling, wildcard_search


class KGramTests(unittest.TestCase):
    def setUp(self):
        self.index = KGramIndex({"cat": {1: 1}, "car": {2: 2}, "cart": {1: 4},
                                 "dog": {2: 3}, "a": {3: 1}})
        self.options = dict(lowercase=True, stopword_removal=False, hyphen_mode="split",
                            numeric_removal=True, morphology="stemming")

    def test_grams(self):
        self.assertEqual(kgrams("cat"), {"$ca", "cat", "at$"})
        self.assertEqual(kgrams("a"), {"$a$"})
        self.assertEqual(kgrams(""), set())
        self.assertEqual(kgrams("a", 5), set())
        for invalid in (0, -1, True, 2.5):
            with self.assertRaises(ValueError):
                kgrams("cat", invalid)
        self.assertEqual(self.index.candidates(["$ca"]), {"cat", "car", "cart"})
        self.assertEqual(self.index.candidates(["$ca", "at$"]), {"cat"})
        self.assertEqual(jaccard({"a", "b"}, {"b", "c"}), 1/3)

    def test_wildcards(self):
        for pattern in ("ca*", "*at", "*ar*", "c?r", "*a?*", "?", "?*", "zz*"):
            regex = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
            expected = sorted(t for t in self.index.postings if re.fullmatch(regex, t))
            self.assertEqual(expand(self.index, pattern)[1], expected)
        self.assertEqual(len(expand(self.index, "?")[0]), len(self.index.postings))

    def test_distance(self):
        for left, right, distance in (("", "a", 1), ("cat", "at", 1), ("cat", "car", 1),
                                      ("ca", "ac", 2), ("kitten", "sitting", 3)):
            self.assertEqual(edit_distance(left, right), distance)
            self.assertEqual(edit_distance(left, right, distance), distance)

    def test_recall(self):
        terms = ["".join(chars) for n in range(1, 6) for chars in itertools.product("ab", repeat=n)]
        for k in (1, 2, 3, 5):
            index = KGramIndex({term: {1: 1} for term in terms}, k)
            for query in terms + ["cab", "aca"]:
                for limit in (1, 2):
                    expected = {t for t in terms if edit_distance(query, t) <= limit}
                    actual = spelling(index, query, limit)["suggestions"]
                    self.assertEqual({row["term"] for row in actual}, expected)

    def test_ranking(self):
        index = KGramIndex({"cat": {1: 1}, "cut": {2: 2}, "cit": {3: 2}})
        self.assertEqual([r["term"] for r in spelling(index, "cot", 1)["suggestions"]],
                         ["cit", "cut", "cat"])
        self.assertEqual(spelling(index, "", 2)["suggestions"], [])

    def test_boolean_and_preprocessing(self):
        self.assertEqual(wildcard_search(self.index, "CA* dogs", self.options)["document_ids"], [2])
        self.assertEqual(wildcard_search(self.index, "CA* dog", self.options, "OR")["document_ids"], [2, 1])
        for query in ("ca* unknown", "", "123"):
            self.assertEqual(wildcard_search(self.index, query, self.options)["document_ids"], [])
