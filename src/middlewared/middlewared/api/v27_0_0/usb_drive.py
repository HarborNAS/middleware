from typing import Literal

from pydantic import Field

from middlewared.api.base import BaseModel, single_argument_args


__all__ = [
    "UsbDriveEntry",
    "UsbDriveQueryArgs",
    "UsbDriveQueryResult",
    "UsbDriveMountArgs",
    "UsbDriveMountResult",
    "UsbDriveUnmountArgs",
    "UsbDriveUnmountResult",
    "UsbDriveEjectArgs",
    "UsbDriveEjectResult",
    "UsbDriveQueryAddedEvent",
    "UsbDriveQueryChangedEvent",
    "UsbDriveQueryRemovedEvent",
]


class UsbDriveEntry(BaseModel):
    id: str = Field(description="Unique identifier for the USB drive (device name like 'sda').")
    name: str = Field(description="Device name (e.g., 'sda').")
    serial: str | None = Field(description="Serial number of the USB drive.")
    vendor: str | None = Field(description="Vendor name of the USB drive.")
    model: str | None = Field(description="Model name of the USB drive.")
    size: int | None = Field(description="Size of the USB drive in bytes.")
    mountpoint: str | None = Field(description="Current mount point path, or null if not mounted.")
    fstype: str | None = Field(description="Filesystem type (e.g., 'vfat', 'ntfs', 'ext4').")
    label: str | None = Field(description="Filesystem label if available.")
    readonly: bool | None = Field(default=False, description="Whether the drive or partition is mounted read-only.")
    bus: int | None = Field(description="USB bus number.")
    dev: int | None = Field(description="USB device number.")
    partitions: list[dict] | None = Field(description="List of partitions on the drive.")


class UsbDriveQueryArgs(BaseModel):
    query_filters: list = Field(default=[], description="Query filters to apply to the USB drive listing.")
    query_options: dict = Field(default={}, description="Query options for sorting and pagination.")


class UsbDriveQueryResult(BaseModel):
    result: list[UsbDriveEntry] = Field(description="List of connected USB storage drives.")


@single_argument_args("usb_drive_mount")
class UsbDriveMountArgs(BaseModel):
    id: str = Field(description="Device name of the USB drive to mount (e.g., 'sda1').")
    options: dict = Field(default={}, description="Optional mount options.")


class UsbDriveMountResult(BaseModel):
    result: str = Field(description="Mount point path where the USB drive was mounted.")


@single_argument_args("usb_drive_unmount")
class UsbDriveUnmountArgs(BaseModel):
    id: str = Field(description="Device name of the USB drive to unmount (e.g., 'sda1').")
    force: bool = Field(default=False, description="Force unmount even if the device is busy.")


class UsbDriveUnmountResult(BaseModel):
    result: Literal[True] = Field(description="Returns `true` when the USB drive is successfully unmounted.")


@single_argument_args("usb_drive_eject")
class UsbDriveEjectArgs(BaseModel):
    id: str = Field(description="Device name of the USB drive to eject (e.g., 'sda').")


class UsbDriveEjectResult(BaseModel):
    result: Literal[True] = Field(description="Returns `true` when the USB drive is successfully ejected.")


class UsbDriveQueryAddedEvent(BaseModel):
    id: str = Field(description="Device name of the added USB drive.")
    fields: UsbDriveEntry = Field(description="Details of the added USB drive.")


class UsbDriveQueryChangedEvent(BaseModel):
    id: str = Field(description="Device name of the changed USB drive.")
    fields: UsbDriveEntry = Field(description="Updated details of the changed USB drive.")


class UsbDriveQueryRemovedEvent(BaseModel):
    id: str = Field(description="Device name of the removed USB drive.")
