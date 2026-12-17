# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
import sys

import cleanup


def test_dry_run_lists_module5_secret_and_bucket(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["cleanup.py"])
    cleanup.main()
    out = capsys.readouterr().out
    assert f"  {cleanup.RUNTIME_SECRET_NAME}\n" in out
    assert f"  {cleanup.CODE_BUCKET_PREFIX}-<account-id>-{cleanup.REGION}\n" in out


def test_untagged_resource_is_skipped():
    deleted = []
    cleanup.delete_if_tagged(lambda: {}, lambda **kw: deleted.append(kw), "Secret x", Name="x")
    cleanup.delete_if_tagged(lambda: {cleanup.TAG_KEY: cleanup.TAG_VALUE},
                             lambda **kw: deleted.append(kw), "Secret y", Name="y")
    assert deleted == [{"Name": "y"}]
