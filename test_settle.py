import unittest
from settle import eligible, pages, rotate

class SettlementTests(unittest.TestCase):
    def test_times(self):
        btc = dict(hour=100, step=60, winner="")
        self.assertFalse(eligible(btc,219))
        self.assertTrue(eligible(btc,220))
        self.assertFalse(eligible(dict(btc,winner="NO"),400))
        game = dict(hour=100,fixture=[],winner="")
        self.assertFalse(eligible(game,99))
        self.assertTrue(eligible(game,100))
        self.assertFalse(eligible(dict(game,winner="YES"),200))

    def test_more_than_100(self):
        def read(method, before):
            end=int(before) or 121
            return [dict(index=str(i)) for i in range(end,max(0,end-10),-1)]
        self.assertEqual([int(m["index"]) for m in pages(read)],list(range(121,0,-1)))

    def test_rotation(self):
        for count in range(1, 30):
            rows = list(range(count))
            seen = set()
            for i in range(count):
                seen.update(rotate(rows, i*900)[:4])
            self.assertEqual(seen, set(rows))
