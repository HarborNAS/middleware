import tarfile


def rootfs_filter(member: tarfile.TarInfo, dest_path: str) -> tarfile.TarInfo:
    """Reject rootfs members escaping ``dest_path`` while preserving Unix mode bits."""
    # tar_filter rejects members that land outside dest_path but masks the mode to 0o755.
    # A rootfs needs its setuid binaries and its sticky 1777 /tmp, so the original mode is put back.
    return tarfile.tar_filter(member, dest_path).replace(mode=member.mode, deep=False)
