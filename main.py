# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except OSError as e:
        print(f"파일을 읽을 수 없습니다: {e}")
        return []
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        최솟값 = -설정["최댓값"] if 설정["이름"] == "소비기록" else 0
        if 값 < 최솟값 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def _집계하기(남김):
    """분류별 통계와 전체 합계를 계산한다."""
    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 합계:
            합계[분류] = 0
            건수[분류] = 0
            최대[분류] = 값

        합계[분류] += 값
        건수[분류] += 1
        if 값 > 최대[분류]:
            최대[분류] = 값
        전체합 += 값

    return 합계, 건수, 최대, 전체합


def _합계_출력(합계, 단위):
    print()
    print("[분류별 합계]")
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %-12s %10s %s" % (분류, format(합계[분류], ","), 단위))


def _건수_출력(건수):
    print()
    print("[분류별 건수]")
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" % (분류, format(건수[분류], ",")))


def _최댓값_출력(최대, 단위):
    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" % (분류, format(최대[분류], ","), 단위))


def _평균_출력(전체합, 행수, 단위):
    print()
    if 행수 > 0:
        print("전체 평균: %.1f %s" % (전체합 / 행수, 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 분석하고_출력하기(남김, 설정):
    """집계 결과와 설정을 계산·출력 함수에 전달한다."""
    합계, 건수, 최대, 전체합 = _집계하기(남김)
    단위 = 설정["단위"]

    _합계_출력(합계, 단위)
    _건수_출력(건수)
    _최댓값_출력(최대, 단위)
    _평균_출력(전체합, len(남김), 단위)


def _이상치_분리하기(남김, 기준):
    """기준 금액 이상인 행을 일반 분석 대상에서 분리한다."""
    분석대상 = [행 for 행 in 남김 if 행[2] < 기준]
    이상치 = [행 for 행 in 남김 if 행[2] >= 기준]
    return 분석대상, 이상치


def _이상치_출력(이상치, 설정):
    """기준 금액 이상인 소비 내역을 별도로 출력한다."""
    기준 = 설정.get("이상치기준")
    if 기준 is None:
        return

    print()
    print("[이상치 지출: 기준 %s원 이상]" % format(기준, ","))
    if not 이상치:
        print("  해당 내역이 없습니다")
        return

    for 날짜, 분류, 금액 in 이상치:
        print("  %s  %-12s %10s %s" % (
            날짜, 분류, format(금액, ","), 설정["단위"]))


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    이상치 = []
    기준 = 설정.get("이상치기준")
    if 기준 is not None:
        남김, 이상치 = _이상치_분리하기(남김, 기준)

    print("분석할 행 수: %d" % len(남김))
    if 기준 is not None:
        print("이상치 행 수: %d" % len(이상치))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    _이상치_출력(이상치, 설정)


if __name__ == "__main__":
    main()
