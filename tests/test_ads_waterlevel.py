"""Tests for the ADS1115 Water Level integration."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.ads_waterlevel.config_flow import ADSConnectionError
from custom_components.ads_waterlevel.const import (
    CONF_I2C_ADDRESS,
    CONF_I2C_BUS,
    CONF_TANK_CHANNEL,
    CONF_TANK_DIVIDER_RATIO,
    CONF_TANK_EMPTY_V,
    CONF_TANK_FULL_V,
    CONF_TANK_INVERT,
    CONF_TANK_MAPPING,
    CONF_TANK_MODE,
    CONF_TANK_NAME,
    CONF_TANK_R_PULLUP,
    CONF_TANK_V_MAX,
    CONF_TANK_V_REF,
    CONF_TANKS,
    DOMAIN,
)

HUB = {CONF_I2C_BUS: 1, CONF_I2C_ADDRESS: 0x48}
TANK_FORM: dict[str, Any] = {
    CONF_TANK_NAME: "Fresh water",
    CONF_TANK_CHANNEL: 1,
    CONF_TANK_MODE: "voltage",
    CONF_TANK_V_MAX: 3.3,
    CONF_TANK_INVERT: False,
    CONF_TANK_DIVIDER_RATIO: 1.0,
    CONF_TANK_R_PULLUP: 47000,
    CONF_TANK_V_REF: 3.3,
    CONF_TANK_EMPTY_V: 0.3,
    CONF_TANK_FULL_V: 2.3,
}
TANK_DATA: dict[str, Any] = {
    CONF_TANK_NAME: "Fresh water",
    CONF_TANK_CHANNEL: 1,
    CONF_TANK_MODE: "voltage",
    CONF_TANK_V_MAX: 3.3,
    CONF_TANK_INVERT: False,
    CONF_TANK_DIVIDER_RATIO: 1.0,
    CONF_TANK_R_PULLUP: 47000,
    CONF_TANK_V_REF: 3.3,
    CONF_TANK_MAPPING: [{"v": 0.3, "l": 0.0}, {"v": 2.3, "l": 100.0}],
}


class FakeADS:
    """Stands in for the ADS1115 driver (no I2C bus in the test run)."""

    def __init__(self, bus_num: int, address: int) -> None:
        self.opened = False

    def open(self) -> None:
        self.opened = True

    def close(self) -> None:
        self.opened = False

    def read_channel_voltage(self, channel: int) -> float:
        return 1.3  # halfway between 0.3 V (empty) and 2.3 V (full)


def _entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id="1_0x48",
        title="ADS1115 @ 0x48",
        data={**HUB, CONF_TANKS: [TANK_DATA]},
    )


async def test_user_flow_creates_entry_with_one_tank(hass: HomeAssistant) -> None:
    """Hub, one tank, then finish: the entry carries the tank and a linear mapping."""
    with patch(
        "custom_components.ads_waterlevel.config_flow._probe_ads", AsyncMock()
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        assert result["step_id"] == "user"
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], HUB
        )

    assert result["step_id"] == "tank"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], TANK_FORM
    )
    assert result["step_id"] == "add_another"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"add_another": False}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_I2C_ADDRESS] == 0x48
    (tank,) = result["data"][CONF_TANKS]
    assert tank[CONF_TANK_NAME] == "Fresh water"
    assert tank[CONF_TANK_MAPPING] == [
        {"v": 0.3, "l": 0.0},
        {"v": 2.3, "l": 100.0},
    ]


async def test_user_flow_reports_missing_adc(hass: HomeAssistant) -> None:
    """No ADS1115 at the address: ``cannot_connect``."""
    with patch(
        "custom_components.ads_waterlevel.config_flow._probe_ads",
        AsyncMock(side_effect=ADSConnectionError),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], HUB
        )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_options_flow_edits_a_tank(hass: HomeAssistant) -> None:
    """Pick the tank, change its voltage range and calibration, save."""
    entry = _entry()
    entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"tank": "Fresh water"}
    )
    assert result["step_id"] == "tank"

    form = {k: v for k, v in TANK_FORM.items() if k != CONF_TANK_NAME}
    form[CONF_TANK_EMPTY_V] = 0.4
    form[CONF_TANK_FULL_V] = 2.4
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], form
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options["Fresh water_mapping"] == [
        {"v": 0.4, "l": 0.0},
        {"v": 2.4, "l": 100.0},
    ]


async def test_setup_creates_sensors_and_unloads(hass: HomeAssistant) -> None:
    """Each tank gets sensors; the level follows the calibration."""
    entry = _entry()
    entry.add_to_hass(hass)

    with patch("custom_components.ads_waterlevel.ADS1115", FakeADS):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        sensors = {s.entity_id: s.state for s in hass.states.async_all("sensor")}
        assert sensors, "no sensors created"
        level = next(v for k, v in sensors.items() if k.endswith("level"))
        assert float(level) == 50.0
        driver = entry.runtime_data.driver
        assert driver.opened

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED
    assert not driver.opened
