import unittest

from pdf_reuse import inventory, screen


def fixture():
    # Two placements of one object and an independent object with equal samples.
    draws = b"q 100 0 0 100 0 0 cm /A Do 1 0 0 1 1 0 cm /B Do 1 0 0 1 1 0 cm /A Do Q"
    image = (b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 "
             b"/ColorSpace /DeviceGray /BitsPerComponent 8 /Length 4 >>\nstream\nABCD\nendstream")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 200] "
               b"/Resources << /XObject << /A 5 0 R /B 6 0 R >> >> /Contents 4 0 R >>",
               b"<< /Length %d >>\nstream\n%s\nendstream" % (len(draws), draws), image, image]
    pdf = b"%PDF-1.4\n"
    table = b"xref\n0 7\n0000000000 65535 f \n"
    for i, obj in enumerate(objects, 1):
        table += b"%010d 00000 n \n" % len(pdf)
        pdf += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    return pdf + table + b"trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(pdf)


class PDFReuse(unittest.TestCase):
    def test_object_identity(self):
        result = screen(fixture(), 2)
        self.assertEqual((result["eligible"], result["objects"]), (3, 2))
        self.assertEqual([[i["number"] for i in group] for group in result["repeated"]], [[0, 2]])
        self.assertEqual(screen(fixture())["excluded"]["small"], 3)

    def test_version(self):
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            screen(fixture(), receipt={"pdf_sha256": "wrong"})

    def test_exclusions_and_generation(self):
        listing = """page num type width height color comp bpc enc interp object ID
----
1 0 image 200 200 rgb 3 8 jpeg no 22 0
2 1 image 200 200 rgb 3 8 jpeg no 22 1
2 2 smask 200 200 gray 1 8 image no 22 0
2 3 image 200 200 rgb 3 8 image no [inline]
"""
        report, _ = inventory(listing, 96)
        self.assertEqual(report["repeated"], [])
        self.assertEqual(report["excluded"], dict(mask=1, small=0, inline=1))


if __name__ == "__main__":
    unittest.main()
