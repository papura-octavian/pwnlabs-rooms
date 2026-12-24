"""The clock of the duel. Run with: python -m unittest test_duel (it is not part of the image)."""
import os
import tempfile
import unittest
from unittest.mock import patch

from duel import Duel, Side


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.time = 1000.0
        clock = patch("duel.time.time", lambda: self.time)
        clock.start()
        self.addCleanup(clock.stop)
        sides = tuple(Side(name, name, {"rob": "r", "win": "w"}, "") for name in ("ana", "dan"))
        self.duel = Duel(sides, prepare=120, length=600, round_seconds=30, points_to_win=10)

    def in_phase(self, phase, seconds):
        self.duel.phase, self.duel.phase_ends = phase, self.duel.now() + seconds

    def seconds_left(self):
        return self.duel.phase_ends - self.duel.now()

    def test_a_pause_stops_the_clock_and_is_given_back(self):
        self.in_phase("fight", 300)
        self.time += 100
        self.duel.pause()
        self.time += 5000
        self.assertEqual(200, self.seconds_left())
        self.duel.resume()
        self.time += 50
        self.assertEqual(150, self.seconds_left())

    def test_pausing_or_resuming_twice_changes_nothing(self):
        self.in_phase("fight", 300)
        self.duel.pause()
        self.time += 10
        self.duel.pause()
        self.time += 10
        self.duel.resume()
        self.duel.resume()
        self.assertEqual(300, self.seconds_left())

    def test_nobody_scores_during_a_pause(self):
        ana, dan = self.duel.sides
        dan.secret = "PB-1234"
        self.in_phase("fight", 300)
        self.duel.pause()
        self.assertFalse(self.duel.rob(ana, "PB-1234"))
        self.duel.give_point(ana, "x")
        self.assertEqual(0, ana.points)
        self.duel.resume()
        self.assertTrue(self.duel.rob(ana, "PB-1234"))
        self.assertEqual(1, ana.points)

    def test_added_time_makes_the_fight_longer(self):
        self.in_phase("fight", 100)
        self.duel.add_time(300, 2000)
        self.assertEqual(400, self.seconds_left())

    def test_time_added_during_the_preparation_goes_to_the_fight(self):
        self.in_phase("prepare", 60)
        self.duel.add_time(300, 5000)
        self.assertEqual(60, self.seconds_left())
        self.assertEqual(900, self.duel.length)

    def test_the_duel_still_ends_before_the_lab(self):
        self.in_phase("fight", 100)
        self.duel.add_time(300, 290)
        self.assertEqual(200, self.seconds_left())
        self.duel.add_time(300, 100)
        self.assertEqual(200, self.seconds_left())

    def test_less_time_shortens_the_duel_only_when_it_would_outlive_the_lab(self):
        self.in_phase("fight", 400)
        self.duel.add_time(-300, 2000)
        self.assertEqual(400, self.seconds_left())
        self.duel.add_time(-300, 290)
        self.assertEqual(200, self.seconds_left())
        self.duel.add_time(-300, 10)
        self.assertEqual(0, self.seconds_left())

    def test_a_finished_duel_stays_finished(self):
        self.in_phase("over", 0)
        self.duel.add_time(300, 5000)
        self.assertEqual(0, self.seconds_left())

    def test_follows_what_the_platform_writes_once(self):
        with tempfile.TemporaryDirectory() as folder, patch("duel.CLOCK_FILE", os.path.join(folder, "clock")):
            self.in_phase("fight", 100)
            self.duel.follow_session()  # nothing written yet
            with open(os.path.join(folder, "clock"), "a") as file:
                file.write("add 300 2000\nnonsense\nadd -60 1990\npause\n")
            self.duel.follow_session()
            self.duel.follow_session()
            self.assertEqual(400, self.seconds_left())
            self.assertTrue(self.duel.paused)


if __name__ == "__main__":
    unittest.main()
