class GbyzError(Exception):
    """Base class for expected, reportable errors."""


class ContractError(GbyzError):
    """The acceptance contract is malformed or unsupported."""


class SnapshotFormatError(GbyzError):
    """A netlist response or normalized snapshot is structurally unusable."""

