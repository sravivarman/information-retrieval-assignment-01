"""BST and B-Tree algorithms, invariants, postings and retrieval equivalence."""
import random
import unittest

from dictionary_search import BST, BTree, build_dictionaries, tree_search
from inverted_index import build_inverted_index, search


class DictionaryTreeTests(unittest.TestCase):
    def test_empty_and_single_key(self):
        for tree in (BST(), BTree(2)):
            self.assertEqual(tree.validate()['height'], -1)
            self.assertEqual(list(tree.inorder()), [])
            self.assertFalse(tree.search('missing')['found'])
            tree.insert('one', {1: 2})
            self.assertTrue(tree.search('one')['found'])
            self.assertEqual(tree.validate()['key_count'], 1)

    def test_duplicates_replace_posting_reference(self):
        for tree in (BST(), BTree(2)):
            original, replacement = {1: 1}, {2: 4}
            tree.insert('key', original); tree.insert('key', replacement)
            self.assertEqual(tree.key_count, 1)
            self.assertIs(tree.search('key')['postings'], replacement)
            self.assertEqual(list(tree.inorder()), [('key', replacement)])

    def test_splits_random_order_and_traversal(self):
        keys = [f'{i:04}' for i in range(400)]
        random.Random(41).shuffle(keys)
        for degree in (2, 3, 4, 8, 16):
            tree = BTree(degree)
            for key in keys:
                tree.insert(key, {int(key): 1})
                tree.validate()
            stats = tree.validate()
            self.assertEqual(stats['key_count'], len(keys))
            self.assertEqual([k for k,_ in tree.inorder()], sorted(keys))
            self.assertTrue(tree.search(keys[-1])['found'])
            self.assertFalse(tree.search('9999')['found'])

    def test_bst_order_and_iterative_degenerate(self):
        tree = BST()
        for i in range(1500): tree.insert(f'{i:04}', {i: 1})
        self.assertEqual(tree.validate()['height'], 1499)
        self.assertEqual(tree.search('1499')['comparisons'], 1500)
        self.assertEqual(len(list(tree.inorder())), 1500)

    def test_reject_invalid_degree(self):
        for degree in (0, 1, -1, 2.0, True):
            with self.assertRaises(ValueError): BTree(degree)

    def test_postings_and_boolean_ranking_equivalence(self):
        docs = [{'doc_id':1,'tokens':'power converter power'.split()},
                {'doc_id':2,'tokens':'power electronic converter'.split()},
                {'doc_id':3,'tokens':'learning machine'.split()}]
        index = build_inverted_index(docs)['index']
        built = build_dictionaries(index, 2)
        for query in ('power','power converter','machine learning','unknown',''):
            for mode in ('AND','OR'):
                expected=search(index,query,dict(lowercase=True,stopword_removal=False,hyphen_mode='split',numeric_removal=False,morphology='none'),mode)
                for tree in (built['bst'],built['btree']):
                    actual=tree_search(tree,query,dict(lowercase=True,stopword_removal=False,hyphen_mode='split',numeric_removal=False,morphology='none'),mode)
                    self.assertEqual(actual['results'],expected['results'])


if __name__ == '__main__': unittest.main()
