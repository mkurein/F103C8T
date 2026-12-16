"""Host tests for the ELF extractor, with no private key or hardware."""
import struct
import unittest
from sign_superloop_pilot import BASE, SIZE, extract_elf, payload_version

def fake_elf(second=BASE + 32, second_offset=140, second_size=4):
    data = bytearray(144)
    data[:7] = b"\x7fELF\x01\x01\x01"
    entry = BASE + 9
    struct.pack_into("<HHIIIIIHHHHHH", data, 16, 2, 40, 1, entry, 52, 0, 5 << 24, 52, 32, 2, 0, 0, 0)
    struct.pack_into("<8I", data, 52, 1, 120, BASE, BASE, 12, 12, 5, 4)
    struct.pack_into("<8I", data, 84, 1, second_offset, 0x20000000, second, second_size, 16, 6, 4)
    struct.pack_into("<II4s", data, 120, 0x20005000, entry, b"FUZZ")
    data[140:] = b"TEST"
    return data

class ExactImage(unittest.TestCase):
    def test_gap_filled_and_ram_init_uses_physical_address(self):
        data = fake_elf()
        image = extract_elf(data)
        self.assertEqual(image[:12], data[120:132])
        self.assertEqual(image[12:32], bytes([0xff]) * 20)
        self.assertEqual(image[32:], b"TEST")

    def test_overlap_out_of_bounds_and_truncated_file(self):
        for image in [fake_elf(BASE + 8), fake_elf(BASE + SIZE - 3), fake_elf(second_offset=142)]:
            with self.assertRaises(ValueError):
                extract_elf(image)

    def test_wrong_arm_or_reset_vector(self):
        bad = fake_elf()
        bad[18] = 3
        with self.assertRaises(ValueError):
            extract_elf(bad)
        bad = fake_elf()
        bad[124] = 0
        with self.assertRaises(ValueError):
            extract_elf(bad)

    def test_version_extracted_only_from_superloop_banner(self):
        self.assertEqual(payload_version(b"\x00v0.6.2-pilot Dec 16 2026 12:00:00 superloop\x00"), "v0.6.2-pilot")
        with self.assertRaises(ValueError):
            payload_version(b"\x00v0.6.2-pilot Dec 16 2026 12:00:00\x00")

if __name__ == "__main__":
    unittest.main()
