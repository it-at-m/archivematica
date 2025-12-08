import json
import logging
import os
import pathlib
import uuid
from unittest import mock

import pytest
from agentarchives.archivesspace import ArchivesSpaceError
from django.test import TestCase
from django.test.client import Client
from django.urls import reverse

from archivematica.archivematicaCommon.archivematicaFunctions import b64decode_string
from archivematica.dashboard.components.ingest.views_as import get_as_system_client
from archivematica.dashboard.main.models import Access
from archivematica.dashboard.main.models import ArchivesSpaceDIPObjectResourcePairing
from archivematica.dashboard.main.models import DashboardSetting

TEST_USER_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "test_user.json"
SIP_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "sip.json"
JOBS_SIP_COMPLETE_FIXTURE = (
    pathlib.Path(__file__).parent / "fixtures" / "jobs-sip-complete.json"
)


class TestIngest(TestCase):
    fixtures = [TEST_USER_FIXTURE, SIP_FIXTURE, JOBS_SIP_COMPLETE_FIXTURE]

    @pytest.fixture(autouse=True)
    def dashboard_uuid(self, dashboard_uuid):
        return dashboard_uuid

    def setUp(self):
        self.client = Client()
        self.client.login(username="test", password="test")

    @mock.patch("agentarchives.archivesspace.ArchivesSpaceClient._login")
    def test_get_as_system_client(self, __):
        DashboardSetting.objects.set_dict(
            "upload-archivesspace_v0.0",
            {
                "base_url": "http://foobar.tld",
                "user": "user",
                "passwd": "12345",
                "repository": "5",
            },
        )
        client = get_as_system_client()
        assert client.base_url == "http://foobar.tld"
        assert client.user == "user"
        assert client.passwd == "12345"
        assert client.repository == "/repositories/5"

        # It raises error when "base_url" is missing.
        DashboardSetting.objects.set_dict(
            "upload-archivesspace_v0.0",
            {"user": "user", "passwd": "12345", "repository": "5"},
        )
        with pytest.raises(ArchivesSpaceError):
            client = get_as_system_client()

        # It raises error when "base_url" is empty.
        DashboardSetting.objects.set_dict(
            "upload-archivesspace_v0.0",
            {"base_url": "", "user": "user", "passwd": "12345", "repository": "5"},
        )
        with pytest.raises(ArchivesSpaceError):
            client = get_as_system_client()

    def test_normalization_event_detail_view(self):
        """Test the 'Manual normalization event detail' view of a SIP"""
        sip_uuid = "4060ee97-9c3f-4822-afaf-ebdf838284c3"
        url = reverse("ingest:ingest_metadata_event_detail", args=[sip_uuid])
        response = self.client.get(url)
        assert response.status_code == 200
        title = "".join(
            ["<h1>Normalization Event Detail<br />", "<small>test</small>", "</h1>"]
        )
        assert title in response.content.decode("utf8")

    def test_add_metadata_files_view(self):
        """Test the 'Add metadata files' view of a SIP"""
        sip_uuid = "4060ee97-9c3f-4822-afaf-ebdf838284c3"
        url = reverse("ingest:ingest_metadata_add_files", args=[sip_uuid])
        response = self.client.get(url)
        assert response.status_code == 200
        title = "\n    ".join(
            ["<h1>", "  Add metadata files<br />", "  <small>test</small>", "</h1>"]
        )
        assert title in response.content.decode("utf8")

    def test_ingest_upload_get(self):
        sip_uuid = "4060ee97-9c3f-4822-afaf-ebdf838284c3"
        access_target = "description-slug"
        Access.objects.create(
            sipuuid=sip_uuid,
            target=access_target,
        )

        response = self.client.get(
            reverse("ingest:ingest_upload", args=[sip_uuid]),
        )

        assert response.status_code == 200
        assert json.loads(response.content)["target"] == access_target

    def test_ingest_upload_post(self):
        sip_uuid = "4060ee97-9c3f-4822-afaf-ebdf838284c3"
        access_target = "description-slug"

        # Check there is no Access object associated with the SIP yet.
        assert Access.objects.filter(sipuuid=sip_uuid).count() == 0

        response = self.client.post(
            reverse("ingest:ingest_upload", args=[sip_uuid]),
            data={"target": access_target},
        )
        assert response.status_code == 200
        assert json.loads(response.content) == {"ready": True}

        # An Access object was created for the SIP with the right target.
        assert (
            Access.objects.filter(sipuuid=sip_uuid, target=access_target).count() == 1
        )


def _assert_file_node_properties_match_record(file_node, record):
    assert file_node["type"] == "file"
    assert file_node["id"] == record["fileuuid"]
    # the relative path of the node is encoded
    assert b64decode_string(file_node["relative_path"]) == record["relative_path"]
    # the node title is the encoded file name
    assert b64decode_string(file_node["title"]) == os.path.basename(
        record["relative_path"]
    )
    assert file_node["size"] == record["size"]
    assert file_node["tags"] == record["tags"]
    # files are draggable into arrangement by default
    assert not file_node["not_draggable"]


def test_ingest_upload_as_match_shows_deleted_rows(
    admin_client, dashboard_uuid, caplog
):
    caplog.set_level(logging.DEBUG, "archivematica.dashboard")
    dip_uuid = uuid.uuid4()
    file_uuid = uuid.uuid4()
    resource_id = "/repositories/2/archival_objects/1"
    ArchivesSpaceDIPObjectResourcePairing.objects.create(
        dipuuid=dip_uuid,
        fileuuid=file_uuid,
        resourceid=resource_id,
    )
    ArchivesSpaceDIPObjectResourcePairing.objects.create(
        dipuuid=dip_uuid,
        fileuuid=file_uuid,
        resourceid="/repositories/2/archival_objects/2",
    )

    response = admin_client.delete(
        reverse("ingest:ingest_upload_as_match", kwargs={"uuid": dip_uuid}),
        data=json.dumps({"resource_id": resource_id, "file_uuid": str(file_uuid)}),
        content_type="application/json",
    )
    assert response.status_code == 204

    log_record = caplog.records[0]
    assert log_record.message == f"Resource {resource_id} File {file_uuid} matches 1"
