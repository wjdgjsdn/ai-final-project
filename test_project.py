import config
import main


def _행(금액, 날짜="2026-01-01", 분류="쇼핑"):
    return {"날짜": 날짜, "분류": 분류, "금액": 금액}


def test_읽기_csv를_사전으로_읽고_빈셀을_보존한다(tmp_path):
    경로 = tmp_path / "기록.csv"
    경로.write_text(
        "날짜,분류,금액\n2026-01-01,쇼핑,1200\n2026-01-02,환불,\n",
        encoding="utf-8",
    )

    assert main.읽기(경로) == [
        {"날짜": "2026-01-01", "분류": "쇼핑", "금액": "1200"},
        {"날짜": "2026-01-02", "분류": "환불", "금액": ""},
    ]


def test_읽기_없는파일은_오류를출력하고_빈목록을반환한다(tmp_path, capsys):
    결과 = main.읽기(tmp_path / "없음.csv")

    assert 결과 == []
    assert "파일을 읽을 수 없습니다" in capsys.readouterr().out


def test_정제_빈값_숫자오류_범위와_환불경계를_처리한다():
    설정 = config.DOMAINS["소비기록"]
    행들 = [
        _행(None),
        _행(""),
        _행(" \t"),
        _행("abc"),
        _행("1.5"),
        _행("-500000"),
        _행("500000"),
        _행("-500001"),
        _행("500001"),
        _행("0"),
    ]

    남김, 버림 = main.정제(행들, 설정)

    assert 남김 == [
        ("2026-01-01", "쇼핑", -500000),
        ("2026-01-01", "쇼핑", 500000),
        ("2026-01-01", "쇼핑", 0),
    ]
    assert 버림 == {
        "수치가 비어 있음": 3,
        "숫자가 아님": 2,
        "범위 밖": 2,
    }


def test_정제_소비기록이_아닌_도메인은_음수를_제외한다():
    설정 = config.DOMAINS["운동기록"]
    행들 = [
        {"날짜": "2026-01-01", "종목": "달리기", "시간": 값}
        for 값 in ("-1", "0", "300", "301")
    ]

    남김, 버림 = main.정제(행들, 설정)

    assert 남김 == [
        ("2026-01-01", "달리기", 0),
        ("2026-01-01", "달리기", 300),
    ]
    assert 버림["범위 밖"] == 2


def test_분석하고_출력하기_환불을_포함해_합계와_평균을_계산한다(capsys):
    남김 = [
        ("2026-01-01", "쇼핑", 300),
        ("2026-01-02", "쇼핑", -50),
        ("2026-01-03", "식비", 200),
        ("2026-01-04", "식비", 200),
    ]

    main.분석하고_출력하기(남김, config.DOMAINS["소비기록"])
    출력 = capsys.readouterr().out

    assert "[분류별 합계]" in 출력
    assert "400 원" in 출력
    assert "250 원" in 출력
    assert "전체 평균: 162.5 원" in 출력
    assert 출력.index("식비") < 출력.index("쇼핑")


def test_분석하고_출력하기_빈목록은_평균대신_안내를_출력한다(capsys):
    main.분석하고_출력하기([], config.DOMAINS["소비기록"])

    출력 = capsys.readouterr().out
    assert "[분류별 합계]" in 출력
    assert "전체 평균: 분석할 행이 없습니다" in 출력


def test_main_읽기부터_분석까지_연결한다(monkeypatch, capsys):
    설정 = config.DOMAINS["소비기록"]
    monkeypatch.setattr(main.config, "설정", lambda: 설정)
    monkeypatch.setattr(
        main,
        "읽기",
        lambda 경로: [_행(""), _행("-10", 날짜="2026-01-02", 분류="환불")],
    )

    main.main()

    출력 = capsys.readouterr().out
    assert "읽은 행 수: 2" in 출력
    assert "분석할 행 수: 1" in 출력
    assert "전체 평균: -10.0 원" in 출력


def test_main_기준금액이상은_분석에서제외하고_별도로출력한다(
    monkeypatch, capsys
):
    설정 = config.DOMAINS["소비기록"]
    monkeypatch.setattr(main.config, "설정", lambda: 설정)
    monkeypatch.setattr(
        main,
        "읽기",
        lambda 경로: [
            _행("100", 날짜="2026-01-01"),
            _행("-20", 날짜="2026-01-02", 분류="환불"),
            _행("200000", 날짜="2026-01-03", 분류="고액"),
        ],
    )

    main.main()

    출력 = capsys.readouterr().out
    assert "분석할 행 수: 2" in 출력
    assert "이상치 행 수: 1" in 출력
    assert "전체 평균: 40.0 원" in 출력
    assert "[이상치 지출: 기준 200,000원 이상]" in 출력
    assert "2026-01-03  고액" in 출력
    assert "200,000 원" in 출력