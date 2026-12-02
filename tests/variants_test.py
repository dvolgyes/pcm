"""Tests for pre_commit_manager.variants — pure variant analysis logic."""

from pre_commit_manager.variants import (
    HookVariants,
    PropertyVariant,
    collect_variants,
    format_editor_content,
    format_variant_summary,
    is_perfect_match,
    merge_hook_entry,
    parse_editor_result,
    pick_longest,
    pick_most_frequent,
)


class TestCollectVariants:
    def test_identical_entries_no_diffs(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--fix"]},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        assert not v.differing_properties
        assert v.common_properties == {"args": ["--fix"]}

    def test_different_args_produces_variant(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--fix", "--unsafe-fixes"]},
            {"id": "ruff", "args": ["--fix"]},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        assert len(v.differing_properties) == 1
        assert v.differing_properties[0].property_name == "args"

    def test_multiple_differing_props(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"], "exclude": "tests/"},
            {"id": "ruff", "args": ["--check"], "exclude": "docs/"},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        prop_names = {p.property_name for p in v.differing_properties}
        assert prop_names == {"args", "exclude"}

    def test_common_properties_extracted(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"], "language_version": "python3"},
            {"id": "ruff", "args": ["--check"], "language_version": "python3"},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        assert v.common_properties == {"language_version": "python3"}

    def test_correct_counts(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--check"]},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        prop = v.differing_properties[0]
        # most_frequent should be ["--fix"] with count 2
        assert prop.most_frequent == ["--fix"]
        values_dict = dict(prop.values)
        assert values_dict[repr(["--fix"])] == 2
        assert values_dict[repr(["--check"])] == 1

    def test_absent_property_treated_as_diff(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff"},  # no args
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        prop_names = {p.property_name for p in v.differing_properties}
        assert "args" in prop_names

    def test_distinct_entries_and_counts(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--fix"]},
            {"id": "ruff", "args": ["--check"]},
        ]
        v = collect_variants("https://github.com/org/ruff", "ruff", entries)
        assert len(v.entries) == 2
        assert sum(v.entry_counts) == 3

    def test_repo_url_and_hook_id(self) -> None:
        v = collect_variants("https://github.com/org/ruff", "ruff", [{"id": "ruff"}])
        assert v.repo_url == "https://github.com/org/ruff"
        assert v.hook_id == "ruff"


class TestPickMostFrequent:
    def test_clear_winner(self) -> None:
        values = [("a", 5), ("b", 2), ("c", 1)]
        assert pick_most_frequent(values) == "a"

    def test_tie_returns_first(self) -> None:
        values = [("a", 3), ("b", 3)]
        assert pick_most_frequent(values) == "a"

    def test_single_value(self) -> None:
        values = [("only", 1)]
        assert pick_most_frequent(values) == "only"


class TestPickLongest:
    def test_longest_list(self) -> None:
        values = [(repr(["a"]), 1), (repr(["a", "b", "c"]), 1)]
        # pick_longest works on repr'd values for lists
        assert pick_longest(values) == repr(["a", "b", "c"])

    def test_longest_string(self) -> None:
        values = [("short", 1), ("a longer string", 1)]
        assert pick_longest(values) == "a longer string"

    def test_highest_number(self) -> None:
        values = [(repr(1), 1), (repr(10), 1), (repr(5), 1)]
        assert pick_longest(values) == repr(10)

    def test_fallback_to_first(self) -> None:
        """When values are not comparable by length, return first."""
        values = [(repr(None), 1), (repr(None), 1)]
        assert pick_longest(values) == repr(None)


class TestMergeHookEntry:
    def test_merges_common_and_resolutions(self) -> None:
        common = {"language_version": "python3"}
        resolutions = {"args": ["--fix"]}
        result = merge_hook_entry("ruff", common, resolutions)
        assert result == {
            "id": "ruff",
            "language_version": "python3",
            "args": ["--fix"],
        }

    def test_id_always_set(self) -> None:
        result = merge_hook_entry("mypy", {}, {})
        assert result == {"id": "mypy"}

    def test_empty_resolutions(self) -> None:
        common = {"exclude": "tests/"}
        result = merge_hook_entry("ruff", common, {})
        assert result == {"id": "ruff", "exclude": "tests/"}


class TestIsPerfectMatch:
    def test_identical_true(self) -> None:
        a = {"id": "ruff", "args": ["--fix"]}
        b = {"id": "ruff", "args": ["--fix"]}
        assert is_perfect_match(a, b)

    def test_different_args_false(self) -> None:
        a = {"id": "ruff", "args": ["--fix"]}
        b = {"id": "ruff", "args": ["--check"]}
        assert not is_perfect_match(a, b)

    def test_key_order_irrelevant(self) -> None:
        a = {"args": ["--fix"], "id": "ruff"}
        b = {"id": "ruff", "args": ["--fix"]}
        assert is_perfect_match(a, b)

    def test_extra_key_false(self) -> None:
        a = {"id": "ruff", "args": ["--fix"]}
        b = {"id": "ruff", "args": ["--fix"], "exclude": "tests/"}
        assert not is_perfect_match(a, b)

    def test_empty_dicts_match(self) -> None:
        assert is_perfect_match({}, {})


class TestFormatVariantSummary:
    def test_contains_property_names_and_counts(self) -> None:
        variants = HookVariants(
            repo_url="https://github.com/org/ruff",
            hook_id="ruff",
            entries=[
                {"id": "ruff", "args": ["--fix"]},
                {"id": "ruff", "args": ["--check"]},
            ],
            entry_counts=[2, 1],
            differing_properties=[
                PropertyVariant(
                    property_name="args",
                    values=[(repr(["--fix"]), 2), (repr(["--check"]), 1)],
                    most_frequent=["--fix"],
                    longest=["--fix", "--check"],
                ),
            ],
            common_properties={},
        )
        summary = format_variant_summary(variants)
        assert "args" in summary
        assert "2" in summary

    def test_no_diffs_summary(self) -> None:
        variants = HookVariants(
            repo_url="https://github.com/org/ruff",
            hook_id="ruff",
            entries=[{"id": "ruff"}],
            entry_counts=[3],
            differing_properties=[],
            common_properties={},
        )
        summary = format_variant_summary(variants)
        assert "no differences" in summary.lower() or "identical" in summary.lower()

    def test_missing_properties_are_described(self) -> None:
        entries: list[dict[str, object]] = [
            {"id": "ruff"},
            {"id": "ruff"},
            {"id": "ruff", "args": ["--fix"]},
        ]
        variants = collect_variants("https://github.com/org/ruff", "ruff", entries)
        summary = format_variant_summary(variants)
        assert "(not set)" in summary
        assert "<missing>" not in summary
        assert "<object object at" not in summary


class TestFormatEditorContent:
    def test_contains_values(self) -> None:
        prop = PropertyVariant(
            property_name="args",
            values=[(repr(["--fix"]), 2), (repr(["--check"]), 1)],
            most_frequent=["--fix"],
            longest=["--fix", "--check"],
        )
        content = format_editor_content(prop)
        assert "--fix" in content
        assert "--check" in content


class TestParseEditorResult:
    def test_strips_comments_parses_yaml_list(self) -> None:
        text = "# Choose one\n- --fix\n- --unsafe-fixes\n"
        result = parse_editor_result(text)
        assert result == ["--fix", "--unsafe-fixes"]

    def test_parses_yaml_string(self) -> None:
        text = "# comment\ntests/\n"
        result = parse_editor_result(text)
        assert result == "tests/"

    def test_empty_returns_none(self) -> None:
        text = "# only comments\n"
        result = parse_editor_result(text)
        assert result is None

    def test_invalid_returns_none(self) -> None:
        text = ""
        result = parse_editor_result(text)
        assert result is None
