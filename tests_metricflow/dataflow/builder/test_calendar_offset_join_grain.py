from __future__ import annotations

import logging
from typing import Optional, Sequence

import pytest
from metricflow_semantics.specs.time_dimension_spec import TimeDimensionSpec
from metricflow_semantics.specs.time_window import TimeWindow
from metricflow_semantics.test_helpers.metric_time_dimension import (
    MTD,
    MTD_SPEC_ALIEN_DAY,
    MTD_SPEC_DAY,
    MTD_SPEC_MONTH,
    MTD_SPEC_QUARTER,
    MTD_SPEC_WEEK,
    MTD_SPEC_YEAR,
)

from metricflow.dataflow.builder.dataflow_plan_builder import DataflowPlanBuilder
from metricflow_semantic_interfaces.type_enums.date_part import DatePart
from metricflow_semantic_interfaces.type_enums.time_granularity import TimeGranularity

logger = logging.getLogger(__name__)

_MTD_SPEC_YEAR_DATE_PART = TimeDimensionSpec(element_name=MTD, entity_links=(), date_part=DatePart.YEAR)


@pytest.mark.parametrize(
    ("offset_window", "agg_time_dimension_grain", "queried_specs", "expected_grain"),
    [
        # Calendar offsets queried at grains made of whole offset periods join on the offset grain.
        (TimeWindow(count=1, granularity="month"), TimeGranularity.DAY, (MTD_SPEC_QUARTER,), TimeGranularity.MONTH),
        (TimeWindow(count=1, granularity="month"), TimeGranularity.DAY, (MTD_SPEC_YEAR,), TimeGranularity.MONTH),
        (
            TimeWindow(count=2, granularity="month"),
            TimeGranularity.DAY,
            (MTD_SPEC_QUARTER, MTD_SPEC_YEAR),
            TimeGranularity.MONTH,
        ),
        (TimeWindow(count=1, granularity="quarter"), TimeGranularity.DAY, (MTD_SPEC_YEAR,), TimeGranularity.QUARTER),
        # No offset window.
        (None, TimeGranularity.DAY, (MTD_SPEC_QUARTER,), None),
        # Day and week offsets don't clamp at period ends.
        (TimeWindow(count=1, granularity="week"), TimeGranularity.DAY, (MTD_SPEC_MONTH,), None),
        (TimeWindow(count=7, granularity="day"), TimeGranularity.DAY, (MTD_SPEC_WEEK,), None),
        # The agg time dimension is already at the offset grain.
        (TimeWindow(count=1, granularity="month"), TimeGranularity.MONTH, (MTD_SPEC_QUARTER,), None),
        # A queried grain is finer than the offset grain.
        (TimeWindow(count=1, granularity="month"), TimeGranularity.DAY, (MTD_SPEC_DAY, MTD_SPEC_QUARTER), None),
        # Custom grains and date parts may not roll up from the offset grain.
        (TimeWindow(count=1, granularity="month"), TimeGranularity.DAY, (MTD_SPEC_ALIEN_DAY,), None),
        (TimeWindow(count=1, granularity="month"), TimeGranularity.DAY, (_MTD_SPEC_YEAR_DATE_PART,), None),
    ],
)
def test_calendar_offset_join_grain(
    offset_window: Optional[TimeWindow],
    agg_time_dimension_grain: TimeGranularity,
    queried_specs: Sequence[TimeDimensionSpec],
    expected_grain: Optional[TimeGranularity],
) -> None:
    """Check when a standard offset window is joined to the time spine on the offset grain instead of the default."""
    assert (
        DataflowPlanBuilder._get_calendar_offset_join_grain(
            standard_offset_window=offset_window,
            agg_time_dimension_grain=agg_time_dimension_grain,
            queried_agg_time_dimension_specs=queried_specs,
        )
        == expected_grain
    )
