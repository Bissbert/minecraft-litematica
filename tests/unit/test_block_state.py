"""BlockState equality, hashing, and immutability tests."""

from litematica.core.types import AIR, BlockState, to_block_state


def test_basic_construction():
    bs = BlockState("minecraft:stone")
    assert bs.id == "minecraft:stone"
    assert bs.properties == ()


def test_properties_normalized_and_sorted():
    a = BlockState("minecraft:hopper", facing="south", enabled="true")
    b = BlockState("minecraft:hopper", enabled="true", facing="south")
    assert a == b
    # Stored sorted by key
    assert a.properties == (("enabled", "true"), ("facing", "south"))


def test_property_values_coerced_to_str():
    bs = BlockState("minecraft:cactus", age=0)
    assert bs.properties == (("age", "0"),)


def test_equality_and_hash():
    a = BlockState("minecraft:cactus", age="0")
    b = BlockState("minecraft:cactus", age="0")
    c = BlockState("minecraft:cactus", age="1")
    d = BlockState("minecraft:sand")
    assert a == b
    assert a != c
    assert a != d
    assert hash(a) == hash(b)
    assert hash(a) != hash(c)


def test_dict_key_usage():
    cache = {}
    cache[BlockState("minecraft:stone")] = "x"
    cache[BlockState("minecraft:hopper", facing="south")] = "y"
    assert cache[BlockState("minecraft:stone")] == "x"
    assert cache[BlockState("minecraft:hopper", facing="south")] == "y"


def test_with_properties_returns_new_instance():
    base = BlockState("minecraft:hopper", facing="south")
    updated = base.with_properties(facing="north", enabled="true")
    assert base.properties == (("facing", "south"),)
    assert updated.properties == (("enabled", "true"), ("facing", "north"))
    assert base is not updated


def test_to_litemapy_kwargs_roundtrip():
    bs = BlockState("minecraft:hopper", facing="south", enabled="true")
    kwargs = bs.to_litemapy_kwargs()
    assert kwargs == {"facing": "south", "enabled": "true"}


def test_air_singleton():
    assert AIR.id == "minecraft:air"
    assert AIR.properties == ()


def test_to_block_state_coerces_str():
    out = to_block_state("minecraft:stone")
    assert isinstance(out, BlockState)
    assert out.id == "minecraft:stone"


def test_to_block_state_passthrough():
    bs = BlockState("minecraft:cactus", age="0")
    assert to_block_state(bs) is bs
