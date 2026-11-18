import struct

from mrpc_analysis.specific.passive_hv_turn_on_direct.export_amide_3d import (
    _write_analyze_header,
)


def test_analyze_75_header_has_valid_header_key_and_4d_dimensions(tmp_path):
    path = tmp_path / "volume.hdr"
    _write_analyze_header(
        path,
        shape_xyzt=(37, 39, 38, 4),
        spacing_mm=(0.5, 0.5, 0.5),
        origin_index=(18, 19, 17),
    )

    header = path.read_bytes()
    assert len(header) == 348
    assert struct.unpack_from("<i", header, 0)[0] == 348
    assert struct.unpack_from("<i", header, 32)[0] == 16384
    assert header[38:39] == b"r"
    assert struct.unpack_from("<8h", header, 40) == (4, 37, 39, 38, 4, 1, 1, 1)
    assert struct.unpack_from("<h", header, 70)[0] == 16  # DT_FLOAT
    assert struct.unpack_from("<h", header, 72)[0] == 32
