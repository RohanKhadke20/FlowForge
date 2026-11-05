"""Unit Tests for Built-in Deterministic Execution Nodes."""

import pytest
from engine.nodes.builtin.start import StartNode
from engine.nodes.builtin.set_transform import SetTransformNode
from engine.nodes.builtin.condition import ConditionNode
from engine.nodes.builtin.merge import MergeNode
from engine.nodes.builtin.end import EndNode
from engine.nodes.base import NodeExecutionStatus


@pytest.mark.asyncio
async def test_start_node_execution():
    node = StartNode()
    # 1. Fallback to config default_payload
    res1 = await node.execute(
        inputs={},
        config={"default_payload": {"user": "alice", "role": "admin"}},
        context=None
    )
    assert res1.status == NodeExecutionStatus.COMPLETED
    assert res1.outputs["output"] == {"user": "alice", "role": "admin"}

    # 2. Override with trigger_data
    res2 = await node.execute(
        inputs={"trigger_data": {"user": "bob"}},
        config={"default_payload": {"user": "alice"}},
        context=None
    )
    assert res2.status == NodeExecutionStatus.COMPLETED
    assert res2.outputs["output"] == {"user": "bob"}


@pytest.mark.asyncio
async def test_set_transform_node_execution():
    node = SetTransformNode()
    source_data = {
        "user": {
            "profile": {"first_name": "Antigravity", "age": 42},
            "credentials": "secret_password"
        },
        "status": "pending",
        "tags": ["a", "b", "c"]
    }

    config = {
        "pass_through": False,
        "set_fields": {"environment": "production", "active": True},
        "extract_fields": {
            "name": "user.profile.first_name",
            "first_tag": "tags.0"
        }
    }

    res = await node.execute(inputs={"input": source_data}, config=config, context=None)
    assert res.status == NodeExecutionStatus.COMPLETED
    assert res.outputs["output"] == {
        "environment": "production",
        "active": True,
        "name": "Antigravity",
        "first_tag": "a"
    }


@pytest.mark.asyncio
async def test_set_transform_omit_and_pick():
    node = SetTransformNode()
    source_data = {"a": 1, "b": 2, "c": 3, "d": 4}

    # Pick keys
    res_pick = await node.execute(
        inputs={"input": source_data},
        config={"pick_keys": ["a", "c"]},
        context=None
    )
    assert res_pick.outputs["output"] == {"a": 1, "c": 3}

    # Omit keys
    res_omit = await node.execute(
        inputs={"input": source_data},
        config={"omit_keys": ["b", "d"]},
        context=None
    )
    assert res_omit.outputs["output"] == {"a": 1, "c": 3}


@pytest.mark.asyncio
async def test_condition_node_execution():
    node = ConditionNode()

    # Numeric greater than: 100 > 50 -> True branch
    res_true = await node.execute(
        inputs={"value_a": 100, "value_b": 50},
        config={"operator": "gt"},
        context=None
    )
    assert res_true.status == NodeExecutionStatus.COMPLETED
    assert res_true.selected_branches == ["true"]
    assert "true" in res_true.outputs
    assert "false" not in res_true.outputs
    assert res_true.outputs["true"] == 100

    # Numeric less than: 100 < 50 -> False branch
    res_false = await node.execute(
        inputs={"value_a": 100, "value_b": 50},
        config={"operator": "lt"},
        context=None
    )
    assert res_false.status == NodeExecutionStatus.COMPLETED
    assert res_false.selected_branches == ["false"]
    assert "false" in res_false.outputs
    assert "true" not in res_false.outputs

    # Null checks
    res_null = await node.execute(
        inputs={"value_a": None},
        config={"operator": "is_null"},
        context=None
    )
    assert res_null.selected_branches == ["true"]

    # String contains
    res_contains = await node.execute(
        inputs={"value_a": "FlowForge automation platform", "value_b": "Forge"},
        config={"operator": "contains"},
        context=None
    )
    assert res_contains.selected_branches == ["true"]


@pytest.mark.asyncio
async def test_merge_node_combine_keys_and_conflict():
    node = MergeNode()

    # Successful combine without conflict
    res_ok = await node.execute(
        inputs={
            "in_1": {"branch_a_result": "data_1"},
            "in_2": {"branch_b_result": "data_2"},
        },
        config={"policy": "combine_keys", "conflict_policy": "fail"},
        context=None
    )
    assert res_ok.status == NodeExecutionStatus.COMPLETED
    assert res_ok.outputs["merged"] == {
        "branch_a_result": "data_1",
        "branch_b_result": "data_2"
    }

    # Conflict detection with policy == 'fail'
    res_fail = await node.execute(
        inputs={
            "in_1": {"shared_key": "val_1"},
            "in_2": {"shared_key": "val_2"},
        },
        config={"policy": "combine_keys", "conflict_policy": "fail"},
        context=None
    )
    assert res_fail.status == NodeExecutionStatus.FAILED
    assert "Merge conflict detected on key 'shared_key'" in res_fail.error_message

    # Conflict resolution with policy == 'overwrite_with_last'
    res_overwrite = await node.execute(
        inputs={
            "in_1": {"shared_key": "val_1"},
            "in_2": {"shared_key": "val_2"},
        },
        config={"policy": "combine_keys", "conflict_policy": "overwrite_with_last"},
        context=None
    )
    assert res_overwrite.status == NodeExecutionStatus.COMPLETED
    assert res_overwrite.outputs["merged"]["shared_key"] == "val_2"


@pytest.mark.asyncio
async def test_merge_node_as_list():
    node = MergeNode()
    res = await node.execute(
        inputs={"in_1": "apple", "in_2": "banana", "in_3": "cherry"},
        config={"policy": "as_list"},
        context=None
    )
    assert res.status == NodeExecutionStatus.COMPLETED
    assert res.outputs["merged"] == ["apple", "banana", "cherry"]


@pytest.mark.asyncio
async def test_end_node_execution():
    node = EndNode()
    res = await node.execute(
        inputs={"input": {"final_key": "final_value"}},
        config={},
        context=None
    )
    assert res.status == NodeExecutionStatus.COMPLETED
    assert res.outputs["result"] == {"final_key": "final_value"}
