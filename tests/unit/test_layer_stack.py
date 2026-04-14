"""Unit tests for the LayerStack / Layer Y-layout DSL (F.1)."""

from __future__ import annotations

import pytest

from litematica.templates.farms.layout import Layer, LayerStack


# ---------------------------------------------------------------------------
# Layer unit tests
# ---------------------------------------------------------------------------


class TestLayer:
    """Layer geometry properties."""

    def test_single_rep_total_height_equals_height(self):
        layer = Layer(name="floor", height=3, count=1, stride=0, min_y=0)
        assert layer.total_height == 3

    def test_single_rep_max_y(self):
        layer = Layer(name="floor", height=3, count=1, stride=0, min_y=5)
        assert layer.max_y == 7  # 5 + 3 - 1

    def test_single_rep_center_y(self):
        layer = Layer(name="floor", height=4, count=1, stride=0, min_y=0)
        assert layer.center_y == 2  # 0 + 4 // 2

    def test_multi_rep_contiguous_total_height(self):
        # 3 reps of height=2, stride=0 (contiguous) → 3*2 = 6
        layer = Layer(name="cactus", height=2, count=3, stride=0, min_y=0)
        assert layer.total_height == 6

    def test_multi_rep_with_stride_total_height(self):
        # 3 reps of height=4, stride=7 →  4 + 2*(7) = 18
        layer = Layer(name="cactus", height=4, count=3, stride=7, min_y=0)
        assert layer.total_height == 4 + 2 * 7

    def test_y_for_first_rep(self):
        layer = Layer(name="cactus", height=4, count=3, stride=7, min_y=10)
        assert layer.y_for(0) == 10

    def test_y_for_second_rep(self):
        layer = Layer(name="cactus", height=4, count=3, stride=7, min_y=10)
        assert layer.y_for(1) == 10 + 7

    def test_y_for_third_rep(self):
        layer = Layer(name="cactus", height=4, count=3, stride=7, min_y=10)
        assert layer.y_for(2) == 10 + 2 * 7

    def test_y_for_out_of_range_raises(self):
        layer = Layer(name="cactus", height=4, count=2, stride=7, min_y=0)
        with pytest.raises(IndexError, match="2 repetition"):
            layer.y_for(2)

    def test_y_for_negative_raises(self):
        layer = Layer(name="cactus", height=4, count=2, stride=7, min_y=0)
        with pytest.raises(IndexError):
            layer.y_for(-1)

    def test_contiguous_stride_uses_height_as_step(self):
        """stride=0 means reps are contiguous; step = height."""
        layer = Layer(name="band", height=3, count=4, stride=0, min_y=0)
        assert layer.y_for(0) == 0
        assert layer.y_for(1) == 3
        assert layer.y_for(2) == 6
        assert layer.y_for(3) == 9


# ---------------------------------------------------------------------------
# LayerStack unit tests
# ---------------------------------------------------------------------------


class TestLayerStack:
    """LayerStack cursor, named layers, and geometry queries."""

    def test_empty_stack_top_y_is_base_minus_one(self):
        stack = LayerStack(base_y=0)
        assert stack.top_y == -1  # cursor starts at 0, top = cursor - 1

    def test_empty_stack_nonzero_base(self):
        stack = LayerStack(base_y=10)
        assert stack.top_y == 9

    def test_add_advances_cursor(self):
        stack = LayerStack(base_y=0)
        layer = stack.add("a", height=3)
        assert layer.min_y == 0
        assert stack.top_y == 2  # occupies Y 0-2

    def test_second_layer_starts_after_first(self):
        stack = LayerStack(base_y=0)
        a = stack.add("a", height=3)
        b = stack.add("b", height=2)
        assert a.min_y == 0
        assert b.min_y == 3
        assert stack.top_y == 4

    def test_get_returns_layer(self):
        stack = LayerStack(base_y=0)
        stack.add("foundation", height=5)
        layer = stack.get("foundation")
        assert layer.name == "foundation"
        assert layer.height == 5

    def test_duplicate_name_raises(self):
        stack = LayerStack(base_y=0)
        stack.add("floor", height=2)
        with pytest.raises(ValueError, match="Duplicate"):
            stack.add("floor", height=3)

    def test_multi_rep_layer_cursor_advances_by_total_height(self):
        stack = LayerStack(base_y=0)
        layer = stack.add("cactus", height=4, count=3, stride=7)
        # total_height = 4 + 2*7 = 18 → cursor = 18 → top_y = 17
        assert layer.total_height == 18
        assert stack.top_y == 17

    def test_base_y_offsets_all_layers(self):
        stack = LayerStack(base_y=10)
        a = stack.add("a", height=2)
        b = stack.add("b", height=3)
        assert a.min_y == 10
        assert b.min_y == 12
        assert stack.top_y == 14

    def test_three_contiguous_layers(self):
        """Classic farm layout: collection → hopper → water → pedestal."""
        stack = LayerStack(base_y=0)
        coll = stack.add("collection", height=3)
        hop = stack.add("hopper_chain", height=1)
        water = stack.add("water_cascade", height=5)
        ped = stack.add("pedestals", height=3)
        pane = stack.add("panes", height=1)

        assert coll.min_y == 0
        assert hop.min_y == 3
        assert water.min_y == 4
        assert ped.min_y == 9
        assert pane.min_y == 12
        assert stack.top_y == 12

    def test_top_y_with_multi_rep(self):
        stack = LayerStack(base_y=0)
        stack.add("base", height=4)
        cactus = stack.add("cactus", height=4, count=2, stride=7)
        # cactus: min_y=4, total_height=4+7=11, max_y=14 → cursor=15, top=14
        assert cactus.y_for(0) == 4
        assert cactus.y_for(1) == 4 + 7
        assert stack.top_y == 14

    def test_center_y_midpoint(self):
        stack = LayerStack(base_y=0)
        layer = stack.add("block", height=6)
        assert layer.center_y == 3  # 0 + 6//2

    def test_min_max_y_single(self):
        stack = LayerStack(base_y=5)
        layer = stack.add("block", height=4)
        assert layer.min_y == 5
        assert layer.max_y == 8  # 5 + 4 - 1

    # ------------------------------------------------------------------
    # Regression: cactus farm Y values
    # ------------------------------------------------------------------

    def test_cactus_farm_layer0_y_values(self):
        """LayerStack reproduces the exact Y values from CactusFarm(width=10)."""
        from litematica.templates.farms.cactus_channel import (
            BASE_WATER_Y,
            CactusFarm,
        )

        farm = CactusFarm("channel", 10, 10, 1, "test")
        layout = farm._layout

        assert layout.get("t6_struct").y_for(0) == farm._t6_struct_y_for_layer(0)
        assert layout.get("pedestals").y_for(0) == farm._y_cf_0
        assert layout.get("panes").y_for(0) == farm._y_pane_0
        assert layout.top_y == farm.total_y - 1

    def test_cactus_farm_multilayer_y_values(self):
        """LayerStack y_for(i) agrees with _t6_struct_y_for_layer(i) for 3 layers."""
        from litematica.templates.farms.cactus_channel import CactusFarm

        farm = CactusFarm("channel", 10, 10, 3, "test3L")
        layout = farm._layout

        for i in range(3):
            assert layout.get("t6_struct").y_for(i) == farm._t6_struct_y_for_layer(i), (
                f"t6_struct mismatch at layer {i}"
            )
            assert layout.get("pedestals").y_for(i) == farm._y_cf_0 + i * farm._stride, (
                f"pedestals mismatch at layer {i}"
            )
