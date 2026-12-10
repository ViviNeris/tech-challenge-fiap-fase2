from tc_alfabetizacao.bronze.report import build_report


def _row(read, written):
    return {
        "tabela": "t", "status": "sucesso", "linhas_lidas": read,
        "linhas_gravadas": written, "bytes_gravados": 1048576, "duracao_s": 1.0,
    }


def test_report_ok_when_read_equals_written():
    assert "**OK**" in build_report([_row(5, 5)], "p.d.t", "r1")


def test_report_flags_row_mismatch():
    assert "**FALHOU**" in build_report([_row(5, 4)], "p.d.t", "r1")