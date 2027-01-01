"""Asset-free tests for Valor local source generators."""
from hashlib import sha256
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

TOOLS = Path(__file__).resolve().parents[1] / "weapons/charge-blade/valor/tools"
sys.path.insert(0, str(TOOLS))

import command_builder
import motion_clips
import private_inputs
import red_tables
import resource_headers


class CommandTools(unittest.TestCase):
    def test_native_row_and_regional_literal(self):
        command = tuple(range(8))
        self.assertEqual(command_builder.native_row(command, (5, 7, 9)), (*command, 7, 9, 5))
        with self.assertRaises(AssertionError):
            command_builder.native_row(command, (5.5, 7, 9))
        text = b"0x0100aaaa 0x1 0x00123456 0x12 0x0100aaaa"
        self.assertEqual(command_builder.regional_header(text, {0x0100aaaa: 0x0100bbbb}),
                         b"0x0100bbbb 0x1 0x00123456 0x12 0x0100bbbb")

    def test_red_generators(self):
        def row(group, action, key=0, start=0):
            return (group, action, 0, 0, key, 0, 0, 0, start, 0, 0)
        end = red_tables.END
        native = [row(4, 1), row(4, 0x29, 0x13), *(row(4, n) for n in range(2, 9)), end]
        steps = [row(0, n, start=120) for n in (0xb8, 0xb7, 0xb6)]
        result = red_tables.red_ii(native, steps)
        self.assertEqual(result[:6], [native[0], row(4, 0x29, 0x12), *native[2:6]])
        self.assertEqual(result[6:9], steps)
        self.assertEqual(result[9:], native[6:])
        prefix = [row(4, n) for n in (1, 2, 3)]
        stock = [*prefix, row(4, 0x4c), end]
        valor = [*prefix, row(4, 0x43), row(4, 0x47), *(row(4, n) for n in range(7, 11)), end]
        side = red_tables.red_side(stock, valor, valor)
        self.assertEqual(side[4], stock[3])
        self.assertEqual(side[:4] + side[5:], valor[:4] + valor[5:])
        with self.assertRaises(ValueError):
            red_tables.red_side(stock, valor, [*valor[:-1], row(4, 0)])

    def test_private_extraction_and_store(self):
        declaration = b"constexpr u16 redSwordSide[][11] = {\n    {0xff},\n};\n"
        staged = b"unrelated declaration\n" + declaration + b"\nother code\n"
        self.assertEqual(private_inputs.extract_include(staged, "redSwordSide"), declaration)
        self.assertEqual(private_inputs.extract_include(staged.replace(b"\n", b"\r\n"), "redSwordSide"),
                         declaration.replace(b"\n", b"\r\n"))
        with self.assertRaises(ValueError):
            private_inputs.extract_include(staged + staged, "redSwordSide")
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            key = sha256(declaration).hexdigest()
            private_inputs.store_inputs({key: declaration}, output)
            private_inputs.store_inputs({key: declaration}, output)
            self.assertEqual((output / key).read_bytes(), declaration)
            (output / key).write_bytes(b"bad input")
            with self.assertRaises(ValueError):
                private_inputs.store_inputs({key: declaration}, output)


class ResourceTools(unittest.TestCase):
    def test_arc_reader(self):
        payload = b"synthetic resource"
        packed = zlib.compress(payload)
        entry = struct.pack("<64sIIII", b"fixture", 1, len(packed), 0x40000000 | len(payload), 92)
        archive = struct.pack("<4sHHI", b"ARC\0", 17, 1, 0) + entry + packed
        self.assertEqual(resource_headers.select_resources(archive, ("fixture",)), {"fixture": payload})
        with self.assertRaises(ValueError):
            resource_headers.select_resources(archive[:11], ("fixture",))
        with self.assertRaises(ValueError):
            resource_headers.select_resources(archive[:-1], ("fixture",))
        with self.assertRaises(ValueError):
            resource_headers.select_resources(archive, ("absent",))

    def test_sheathe_vector_writer(self):
        samples = [{"chest_local_wrist_samples": [[0, 0, 0], delta]} for delta in ([1, 0, 0], [0, 2, 0], [0, 0, -3])]
        header = resource_headers.sheathe_header(samples)
        self.assertIn(b"{1.000000f, 0.000000f, 0.000000f}", header)
        self.assertIn(b"{0.000000f, 0.000000f, -1.000000f}", header)
        with self.assertRaises(ValueError):
            resource_headers.sheathe_header(samples[:2])

    def test_relocates_lmt_basis_and_track_data(self):
        # One synthetic 11-codec track with separate keyframes and its basis.
        head, track, data, basis, root = 0x40, 0x80, 0xB0, 0xC0, 0xE0
        motion = bytearray(root + 4 * 0x48 + 4 * 8)
        struct.pack_into("<4sHHI", motion, 0, b"LMT\0", 0x43, 1, head)
        struct.pack_into("<III", motion, head, track, 1, 3)
        struct.pack_into("<II", motion, head + 0x30, 0x00800000, root)
        motion[track] = 11
        struct.pack_into("<II", motion, track + 8, 8, data)
        struct.pack_into("<I", motion, track + 32, basis)
        motion[data:data + 8] = b"keyframe"
        motion[basis:basis + 32] = b"test" * 8
        events = root + 4 * 0x48
        for index in range(4):
            struct.pack_into("<II", motion, root + index * 0x48 + 0x40, 1, events + index * 8)
            struct.pack_into("<II", motion, events + index * 8, 0, 3)
        # Target has a real slot 0, plus a vacant slot 1 in reserved table space.
        target = bytearray(motion)
        struct.pack_into("<H", target, 6, 2)
        final, ledger = motion_clips.copy_clips(bytes(motion), bytes(target), {0: 1}, track_count=1)
        _, dst, _, _, _ = motion_clips.clip_info(final, 1)
        new_basis = struct.unpack_from("<I", final, dst + 32)[0]
        new_data = struct.unpack_from("<I", final, dst + 12)[0]
        self.assertNotEqual(new_basis, basis)
        self.assertEqual(final[new_basis:new_basis + 32], b"test" * 8)
        self.assertEqual(final[new_data:new_data + 8], b"keyframe")
        self.assertEqual(len(ledger), 1)


if __name__ == "__main__":
    unittest.main()
