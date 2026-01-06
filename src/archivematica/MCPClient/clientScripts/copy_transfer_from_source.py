#!/usr/bin/env python
import argparse
import os
from pathlib import Path
from tempfile import mkdtemp

import django

django.setup()
from django.db import transaction

import archivematica.archivematicaCommon.storageService as storage_service
from archivematica.dashboard.main.models import Transfer


class LocationPath:
    """Path wraps a path that is a pair of two values: UUID and path."""

    uuid, path = None, None

    def __init__(self, path, sep=":"):
        self.sep = sep
        parts = path.partition(self.sep)
        if parts[1] != self.sep:
            self.path = parts[0]
        else:
            self.uuid = parts[0]
            self.path = parts[2]

    def parts(self):
        return self.uuid, self.path


def _file_is_an_archive(filepath):
    filepath = filepath.lower()
    return (
        filepath.endswith(".zip")
        or filepath.endswith(".tgz")
        or filepath.endswith(".tar.gz")
    )


def _pad_destination_filepath_if_it_already_exists(filepath, original=None, attempt=0):
    """Pad the destination with numbers until it does not exist."""
    if original is None:
        original = filepath
    filepath = Path(filepath)
    original = Path(original)

    attempt = attempt + 1
    if not filepath.exists():
        return filepath
    if filepath.is_dir():
        return _pad_destination_filepath_if_it_already_exists(
            f"{original.as_posix()}_{attempt}",
            original,
            attempt,
        )

    basedirectory = original.parent
    basename = original.name

    period_position = basename.index(".")
    non_extension = basename[0:period_position]
    extension = basename[period_position:]
    new_basename = f"{non_extension}_{attempt}{extension}"
    new_filepath = basedirectory / new_basename
    return _pad_destination_filepath_if_it_already_exists(
        new_filepath, original, attempt
    )


def _default_transfer_source_location_uuid():
    return storage_service.get_default_location("TS")["uuid"]


def _copy_from_transfer_sources(paths, relative_destination):
    """Copy files from source locations to the currently processing location."""
    processing_location = storage_service.get_first_location(purpose="CP")
    transfer_sources = storage_service.get_location(purpose="TS")
    files = {ts["uuid"]: {"location": ts, "files": []} for ts in transfer_sources}

    for item in paths:
        location, path = LocationPath(item).parts()
        if location is None:
            location = _default_transfer_source_location_uuid()
        if location not in files:
            raise Exception(
                "Location %(location)s is not associated"
                " with this pipeline" % {"location": location}
            )

        source = path.replace(str(files[location]["location"]["path"]), "", 1).lstrip(
            "/"
        )
        last_segment = (
            os.path.basename(source.rstrip("/")) + "/"
            if source.endswith("/")
            else os.path.basename(source)
        )
        destination = os.path.join(
            str(processing_location["path"]),
            relative_destination,
            last_segment,
        ).replace("%sharedPath%", "")
        files[location]["files"].append({"source": source, "destination": destination})

    message = []
    for item in files.values():
        reply, error = storage_service.copy_files(
            item["location"], processing_location, item["files"]
        )
        if reply is None:
            message.append(str(error))
    if message:
        raise Exception(
            "The following errors occurred: %(message)s"
            % {"message": ", ".join(message)}
        )


def _copy_transfer(
    job, source_path, transfer_name, destination_dir, shared_path, transfer_uuid
):
    location, path = LocationPath(source_path).parts()
    if location is None and os.path.abspath(path).startswith(
        os.path.abspath(shared_path)
    ):
        job.pyprint("Transfer already in shared directory; skipping copy.")
        return 0

    tmpdir = mkdtemp(dir=os.path.join(shared_path, "tmp"))
    if _file_is_an_archive(path):
        transfer_dir = tmpdir
        filepath = os.path.join(tmpdir, os.path.basename(path))
        copy_from = path
    else:
        if not transfer_name:
            transfer_name = os.path.basename(path.rstrip("/"))
        transfer_dir = filepath = os.path.join(tmpdir, transfer_name)
        copy_from = os.path.join(path, ".")

    relative_destination = transfer_dir.replace(shared_path, "", 1)
    if location is None:
        location = _default_transfer_source_location_uuid()
    copy_from = f"{location}:{copy_from}" if location else copy_from
    _copy_from_transfer_sources([copy_from], relative_destination)

    dest = _pad_destination_filepath_if_it_already_exists(
        Path(destination_dir) / Path(filepath).name
    )
    Path(filepath).rename(dest)

    dest_db = dest.as_posix().replace(shared_path, "%sharedPath%", 1)
    Transfer.objects.filter(uuid=transfer_uuid).update(currentlocation=dest_db)

    return 0


def call(jobs):
    parser = argparse.ArgumentParser()
    parser.add_argument("source_path", type=str)
    parser.add_argument("transfer_name", type=str)
    parser.add_argument("destination_dir", type=str)
    parser.add_argument("shared_path", type=str)
    parser.add_argument("transfer_uuid", type=str)

    with transaction.atomic():
        for job in jobs:
            with job.JobContext():
                args = parser.parse_args(job.args[1:])
                try:
                    exit_code = _copy_transfer(
                        job,
                        args.source_path,
                        args.transfer_name,
                        args.destination_dir,
                        args.shared_path,
                        args.transfer_uuid,
                    )
                except Exception as err:
                    job.pyprint(f"Failed to copy transfer: {err}")
                    exit_code = 1
                job.set_status(exit_code)
