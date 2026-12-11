import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from gap_analysis import (
    haversine_km, classify, NearestFacilityIndex, build_grid,
    run_gap_analysis, top_underserved_points, build_service_area_mask,
    WELL_SERVED_KM, MODERATE_KM,
)
from shp_reader import Facility


class FakeFacility:
    """Minimal stand-in with the same attrs shape gap_analysis expects."""
    def __init__(self, lon, lat, name, hc_type="Clinic"):
        self.longitude = lon
        self.latitude = lat
        self.attrs = {"name": name, "hc_type": hc_type}


class TestHaversine(unittest.TestCase):
    def test_one_degree_latitude_is_about_111_km(self):
        d = haversine_km(0.0, 0.0, 1.0, 0.0)
        self.assertAlmostEqual(d, 111.19, delta=0.5)

    def test_zero_distance_for_identical_points(self):
        d = haversine_km(6.5, -10.5, 6.5, -10.5)
        self.assertAlmostEqual(d, 0.0, places=6)

    def test_known_city_distance_monrovia_to_gbarnga(self):
        # Monrovia (~6.30N, -10.80) to Gbarnga (~7.00N, -9.47) is
        # roughly 160km by straight line.
        d = haversine_km(6.30, -10.80, 7.00, -9.47)
        self.assertTrue(140 < d < 180, f"expected ~160km, got {d}")


class TestClassify(unittest.TestCase):
    def test_well_served_boundary(self):
        self.assertEqual(classify(0.0), "well_served")
        self.assertEqual(classify(WELL_SERVED_KM), "well_served")

    def test_moderate_band(self):
        self.assertEqual(classify(WELL_SERVED_KM + 0.1), "moderate")
        self.assertEqual(classify(MODERATE_KM), "moderate")

    def test_underserved_band(self):
        self.assertEqual(classify(MODERATE_KM + 0.1), "underserved")
        self.assertEqual(classify(1000.0), "underserved")


class TestNearestFacilityIndex(unittest.TestCase):
    def setUp(self):
        # Three facilities in a line along the equator, 1 degree apart.
        self.facilities = [
            FakeFacility(0.0, 0.0, "A"),
            FakeFacility(1.0, 0.0, "B"),
            FakeFacility(2.0, 0.0, "C"),
        ]
        self.index = NearestFacilityIndex.build(self.facilities)

    def test_query_at_facility_returns_zero_distance(self):
        dist, idx = self.index.nearest([1.0], [0.0])
        self.assertAlmostEqual(dist[0], 0.0, places=3)
        self.assertEqual(self.index.facility_names[idx[0]], "B")

    def test_query_midpoint_picks_nearer_of_two(self):
        # Slightly closer to B than A.
        dist, idx = self.index.nearest([0.6], [0.0])
        self.assertEqual(self.index.facility_names[idx[0]], "B")

    def test_matches_brute_force_haversine(self):
        import numpy as np
        query_lon, query_lat = 1.3, 0.2
        dist, idx = self.index.nearest([query_lon], [query_lat])

        brute = [
            haversine_km(query_lat, query_lon, f.latitude, f.longitude)
            for f in self.facilities
        ]
        expected_idx = int(np.argmin(brute))
        self.assertEqual(idx[0], expected_idx)
        self.assertAlmostEqual(dist[0], brute[expected_idx], places=3)


class TestGridAndFullAnalysis(unittest.TestCase):
    def test_build_grid_covers_bounds(self):
        lons, lats = build_grid(0.0, 0.0, 1.0, 1.0, spacing_km=20.0)
        self.assertTrue(lons.min() <= 0.01)
        self.assertTrue(lats.min() <= 0.01)
        self.assertTrue(lons.max() >= 0.99)
        self.assertTrue(lats.max() >= 0.99)

    def test_run_gap_analysis_classifies_points_near_and_far(self):
        facilities = [FakeFacility(0.0, 0.0, "Only Clinic")]
        result = run_gap_analysis(facilities, min_lon=-1.0, min_lat=-1.0,
                                   max_lon=1.0, max_lat=1.0, spacing_km=20.0)
        self.assertIn("well_served", result["counts"])
        self.assertIn("underserved", result["counts"])
        self.assertEqual(sum(result["counts"].values()), len(result["distances_km"]))
        self.assertAlmostEqual(sum(result["pct"].values()), 100.0, delta=0.2)

    def test_top_underserved_points_sorted_descending(self):
        facilities = [FakeFacility(0.0, 0.0, "Only Clinic")]
        result = run_gap_analysis(facilities, min_lon=-2.0, min_lat=-2.0,
                                   max_lon=2.0, max_lat=2.0, spacing_km=25.0)
        top = top_underserved_points(result, n=5)
        self.assertEqual(len(top), 5)
        distances = [r["distance_to_nearest_facility_km"] for r in top]
        self.assertEqual(distances, sorted(distances, reverse=True))
        # the furthest point should be near a corner of the bounding box
        self.assertGreater(top[0]["distance_to_nearest_facility_km"], 100)


class TestServiceAreaMask(unittest.TestCase):
    def test_excludes_points_far_outside_facility_footprint(self):
        # A small cluster of facilities around the origin.
        facilities = [
            FakeFacility(0.0, 0.0, "A"), FakeFacility(0.2, 0.0, "B"),
            FakeFacility(0.0, 0.2, "C"), FakeFacility(0.2, 0.2, "D"),
            FakeFacility(0.1, 0.1, "E"),
        ]
        mask = build_service_area_mask(facilities, buffer_km=10.0)
        inside = mask([0.1], [0.1])          # right in the middle of the cluster
        far_away = mask([10.0], [10.0])      # ~1500km away - should be excluded
        self.assertTrue(inside[0])
        self.assertFalse(far_away[0])

    def test_run_gap_analysis_reports_exclusions_for_oversized_bbox(self):
        facilities = [
            FakeFacility(0.0, 0.0, "A"), FakeFacility(0.2, 0.0, "B"),
            FakeFacility(0.0, 0.2, "C"), FakeFacility(0.2, 0.2, "D"),
        ]
        # Bounding box much bigger than the facility cluster: most grid
        # points should fall outside the service-area mask.
        result = run_gap_analysis(facilities, min_lon=-5.0, min_lat=-5.0,
                                   max_lon=5.0, max_lat=5.0, spacing_km=50.0,
                                   area_buffer_km=10.0)
        self.assertGreater(result["excluded_outside_area"], 0)
        self.assertEqual(
            result["excluded_outside_area"] + len(result["distances_km"]),
            len(build_grid(-5.0, -5.0, 5.0, 5.0, spacing_km=50.0)[0]),
        )


if __name__ == "__main__":
    unittest.main()
