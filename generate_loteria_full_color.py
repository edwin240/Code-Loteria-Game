from reportlab.lib.colors import HexColor

import generate_loteria as loteria


loteria.OUTPUT_PDF = loteria.ROOT / "Loteria_Arevalo_26_Boards_FULL_COLOR.pdf"
loteria.CARD_INDEX_PDF = loteria.ROOT / "Loteria_Arevalo_Card_Index_FULL_COLOR.pdf"
loteria.BEIGE = HexColor("#CDBFA7")
loteria.CREAM = HexColor("#F4EBDD")
loteria.CLASSIC_RED = HexColor("#A33A3A")
loteria.DARK_BROWN = HexColor("#4A2F24")


if __name__ == "__main__":
    loteria.main()
