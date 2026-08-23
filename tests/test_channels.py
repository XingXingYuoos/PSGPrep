from __future__ import annotations

import unittest

from sleep_kit.channels import resolve_channels
from sleep_kit.errors import ChannelResolutionError
from sleep_kit.models import ChannelSpec


class ChannelResolutionTests(unittest.TestCase):
    def test_pre_referenced_channel_is_selected_without_subtraction(self) -> None:
        specs = (
            ChannelSpec(
                name="C4",
                kind="eeg",
                sources=("C4-M1", "C4"),
                references=("M1",),
                pre_referenced=("C4-M1",),
                reference_required=True,
            ),
        )
        match = resolve_channels(["EEG", "C4 M1", "M1"], specs)[0]
        self.assertEqual(match.source, "C4 M1")
        self.assertIsNone(match.reference)
        self.assertEqual(match.operation, "select_pre_referenced")

    def test_raw_channel_requires_reference(self) -> None:
        specs = (
            ChannelSpec(
                name="C4",
                kind="eeg",
                sources=("C4",),
                references=("A1",),
                reference_required=True,
            ),
        )
        match = resolve_channels(["C4", "A1"], specs)[0]
        self.assertEqual(match.reference, "A1")
        self.assertEqual(match.operation, "subtract_reference")

    def test_ambiguous_normalized_name_fails(self) -> None:
        specs = (ChannelSpec(name="C4", kind="eeg", sources=("C4-M1",)),)
        with self.assertRaises(ChannelResolutionError):
            resolve_channels(["C4 M1", "C4-M1"], specs)

    def test_one_source_cannot_fill_two_outputs(self) -> None:
        specs = (
            ChannelSpec(name="A", kind="eeg", sources=("EEG",)),
            ChannelSpec(name="B", kind="eeg", sources=("EEG",)),
        )
        with self.assertRaises(ChannelResolutionError):
            resolve_channels(["EEG"], specs)


if __name__ == "__main__":
    unittest.main()
