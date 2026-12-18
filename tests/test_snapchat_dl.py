#!/usr/bin/env python
"""Tests for `snapchat_dl` package."""
import json
import os
import shutil
import unittest
from unittest import mock

from snapchat_dl.snapchat_dl import SnapchatDL
from snapchat_dl.utils import APIResponseError
from snapchat_dl.utils import NoStoriesFound
from snapchat_dl.utils import UserNotFoundError


def teardown_module(module):
    shutil.rmtree(".test-data")


class TestSnapchat_dl(unittest.TestCase):
    """Tests for `snapchat_dl` package."""

    def setUp(self):
        """Set up test fixtures."""
        self.snapchat_dl = SnapchatDL(
            limit_story=10,
            quiet=True,
            directory_prefix=".test-data",
            dump_json=True,
        )
        self.test_url = (
            "https://sample-videos.com/video321/mp4/240/big_buck_bunny_240p_1mb.mp4"
        )
        self.test_url404 = "https://google.com/error.html"
        self.username = "invalidusername"
        self.html = open(
            "tests/mock_data/invalidusername.html", "r", encoding="utf8"
        ).read()
        self.html_api_error = open(
            "tests/mock_data/api-error.html", "r", encoding="utf8"
        ).read()
        self.html_nostories = open(
            "tests/mock_data/invalidusername-nostories.html", "r", encoding="utf8"
        ).read()
        self.html_rsc = open(
            "tests/mock_data/rsc-story.html", "r", encoding="utf8"
        ).read()
        self.html_rsc_nostories = open(
            "tests/mock_data/rsc-no-stories.html", "r", encoding="utf8"
        ).read()

    def test_class_init(self):
        """Test snapchat_dl init."""
        self.assertTrue(self.snapchat_dl)

    def test_invalid_username(self):
        """Test snapchat_dl Stories are not available."""
        with self.assertRaises(UserNotFoundError):
            self.snapchat_dl.download("use=rname")

    @mock.patch("snapchat_dl.snapchat_dl.SnapchatDL._api_response")
    def test_api_error(self, api_response):
        """Test snapchat_dl Download."""
        api_response.return_value = self.html_api_error
        with self.assertRaises(APIResponseError):
            self.snapchat_dl.download(self.username)

    @mock.patch("snapchat_dl.snapchat_dl.SnapchatDL._api_response")
    def test_get_stories(self, api_response):
        """Test snapchat_dl Download."""
        api_response.return_value = self.html
        self.snapchat_dl.download(self.username)

    @mock.patch("snapchat_dl.snapchat_dl.SnapchatDL._api_response")
    def test_no_stories(self, api_response):
        """Test snapchat_dl Download."""
        api_response.return_value = self.html_nostories
        with self.assertRaises(NoStoriesFound):
            self.snapchat_dl.download(self.username)

    @mock.patch("snapchat_dl.snapchat_dl.SnapchatDL._api_response")
    def test_get_stories_rsc(self, api_response):
        """Test extracting an active story from RSC flight data."""
        api_response.return_value = self.html_rsc
        stories, user_info, *_ = self.snapchat_dl._web_fetch_story("exampleuser")

        self.assertEqual(len(stories), 2)
        self.assertEqual(user_info, {"username": "exampleuser"})
        self.assertEqual(
            stories[0],
            {
                "snapId": {"value": "snap-image"},
                "snapUrls": {"mediaUrl": "https://example.com/story/image.jpg"},
                "snapMediaType": 0,
                "timestampInSec": {"value": 1700000000},
            },
        )
        self.assertEqual(
            stories[1],
            {
                "snapId": {"value": "snap-video"},
                "snapUrls": {"mediaUrl": "https://example.com/story/video.mp4"},
                "snapMediaType": 1,
                "timestampInSec": {"value": 1700000000},
            },
        )

    @mock.patch("snapchat_dl.snapchat_dl.SnapchatDL._api_response")
    def test_no_stories_rsc(self, api_response):
        """Test an RSC profile page without an active story."""
        api_response.return_value = self.html_rsc_nostories
        with self.assertRaises(NoStoriesFound):
            self.snapchat_dl.download("exampleuser")

    @mock.patch("snapchat_dl.snapchat_dl.requests.get")
    def test_api_response_headers(self, get):
        """Test that Brotli is advertised in the request headers."""
        response = mock.Mock(status_code=200, text="profile")
        get.return_value = response

        self.assertEqual(self.snapchat_dl._api_response("exampleuser"), "profile")
        headers = get.call_args.kwargs["headers"]
        self.assertIn("br", headers["Accept-Encoding"])

    @mock.patch("snapchat_dl.snapchat_dl.requests.get")
    def test_api_response_forbidden(self, get):
        """Test that an unexpected HTTP status raises APIResponseError."""
        get.return_value = mock.Mock(status_code=403, text="Forbidden")

        with self.assertRaises(APIResponseError):
            self.snapchat_dl._api_response("exampleuser")

    @mock.patch("snapchat_dl.snapchat_dl.requests.get")
    def test_api_response_not_found(self, get):
        """Test that a missing profile raises UserNotFoundError."""
        get.return_value = mock.Mock(status_code=404, text="Not Found")

        with self.assertRaises(UserNotFoundError):
            self.snapchat_dl._api_response("exampleuser")
