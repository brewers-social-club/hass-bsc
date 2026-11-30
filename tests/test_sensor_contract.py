"""Static contracts for dynamic Home Assistant RAPT sensors."""

from __future__ import annotations

from pathlib import Path
import unittest


SENSOR_SOURCE = (
    Path(__file__).parents[1]
        / "custom_components"
            / "brewers_social_club"
                / "sensor.py"
                ).read_text(encoding="utf-8")


                class RaptSensorContractTests(unittest.TestCase):
                    def test_discovers_last_measurement_and_rssi_per_controller(self) -> None:
                            discovery = SENSOR_SOURCE.split("for kind in (", maxsplit=1)[1].split("):", maxsplit=1)[0]
                                    for kind in ("temperature", "target_temperature", "gravity", "last_measurement", "rssi"):
                                                self.assertIn(f'"{kind}"', discovery)

                                                    def test_uses_native_home_assistant_device_classes(self) -> None:
                                                            self.assertIn("SensorDeviceClass.TIMESTAMP", SENSOR_SOURCE)
                                                                    self.assertIn("SensorDeviceClass.SIGNAL_STRENGTH", SENSOR_SOURCE)
                                                                            self.assertIn(
                                                                                        "self._attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT",
                                                                                                    SENSOR_SOURCE,
                                                                                                            )


                                                                                                            if __name__ == "__main__":
                                                                                                                unittest.main()
                                                                                                                