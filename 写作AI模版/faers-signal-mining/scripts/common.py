# coding: utf-8
"""Shared statistics, labels and IO for the FAERS signal-mining skill.

All disproportionality formulas here are the ones used by the reference
inclisiran run (ROR/PRR identical bit-for-bit); BCPNN is added on top.

Signal definitions and thresholds live in references/thresholds.md.  Do not
redefine numbers there and here: this module owns the formulas, the reference
file owns the rationale and the default values.
"""
from __future__ import annotations

import json
import math
import os
import re

import duckdb
import numpy as np

SERIOUS_CODES = {"DE": "死亡", "LT": "危及生命", "HO": "住院/住院延长",
                 "DS": "残疾", "CA": "先天异常", "RI": "需干预以避免永久损害",
                 "OT": "其他严重事件"}

COUNTRY_CN = {
    "US": "美国", "GB": "英国", "JP": "日本", "CN": "中国", "FR": "法国", "DE": "德国",
    "IT": "意大利", "ES": "西班牙", "CA": "加拿大", "AU": "澳大利亚", "BR": "巴西",
    "IN": "印度", "KR": "韩国", "NL": "荷兰", "BE": "比利时", "CH": "瑞士", "SE": "瑞典",
    "PL": "波兰", "TR": "土耳其", "IL": "以色列", "TW": "中国台湾", "HK": "中国香港",
    "SG": "新加坡", "MX": "墨西哥", "AR": "阿根廷", "ZA": "南非", "RU": "俄罗斯",
    "UA": "乌克兰", "AE": "阿联酋", "SA": "沙特阿拉伯", "EG": "埃及", "TH": "泰国",
    "MY": "马来西亚", "ID": "印度尼西亚", "PH": "菲律宾", "VN": "越南", "NZ": "新西兰",
    "IE": "爱尔兰", "PT": "葡萄牙", "AT": "奥地利", "DK": "丹麦", "NO": "挪威",
    "FI": "芬兰", "CZ": "捷克", "HU": "匈牙利", "RO": "罗马尼亚", "GR": "希腊",
    "CL": "智利", "CO": "哥伦比亚", "PE": "秘鲁", "VE": "委内瑞拉", "PK": "巴基斯坦",
    "BD": "孟加拉国", "LK": "斯里兰卡", "HR": "克罗地亚", "SI": "斯洛文尼亚",
    "SK": "斯洛伐克", "BG": "保加利亚", "LT": "立陶宛", "LV": "拉脱维亚",
    "EE": "爱沙尼亚", "RS": "塞尔维亚", "CY": "塞浦路斯", "IS": "冰岛",
    "LU": "卢森堡", "CR": "哥斯达黎加", "PA": "巴拿马", "UY": "乌拉圭",
    "EC": "厄瓜多尔", "DO": "多米尼加", "GT": "危地马拉", "EU": "欧洲（未细分）",
    "XX": "未知",
}


# --------------------------------------------------------------------- stats
def ror_prr(a, b, c, d):
    """ROR, 95% CI (Altman), PRR and Yates chi-square.

    A 0.5 continuity correction is applied when any cell is zero, matching the
    reference implementation. ``p_value`` is the chi-square(1 df) tail.
    """
    vals = [a, b, c, d]
    corrected = any(x == 0 for x in vals)
    if corrected:
        a, b, c, d = [x + 0.5 for x in vals]
    ror = (a * d) / (b * c)
    se = math.sqrt(1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d)
    prr = (a / (a + b)) / (c / (c + d))
    chi2 = (a + b + c + d) * (abs(a * d - b * c) - (a + b + c + d) / 2.0) ** 2 / (
        (a + b) * (c + d) * (a + c) * (b + d))
    p = math.erfc(math.sqrt(max(chi2, 0.0) / 2.0))
    return {
        "ROR": ror,
        "ROR_CI_low": math.exp(math.log(ror) - 1.96 * se),
        "ROR_CI_high": math.exp(math.log(ror) + 1.96 * se),
        "PRR": prr,
        "chi2_yates": chi2,
        "p_value": p,
        "corrected_0.5": corrected,
    }


def bcpnn(a, b, c, d, gamma=0.5):
    """Bayesian confidence propagation neural network (BCPNN) IC and IC025.

    IC    = log2( a*N / ((a+b)(a+c)) )
    E(IC) = log2( (a+g)(N+g) / ((a+b+g)(a+c+g)) )
    V(IC) = 1/ln2^2 * [ (N-a)/((a+g)(N+g))
                        + (N-a-b)/((a+b+g)(N+g))
                        + (N-a-c)/((a+c+g)(N+g)) ]
    IC025 = E(IC) - 2*sqrt(V(IC))

    g = 0.5 is the conventional shrinkage term.  This is the widely used
    approximation to the Bayesian posterior IC025; it is a corroborating
    criterion, not a replacement for ROR/PRR.
    """
    N = a + b + c + d
    if N <= 0:
        return {"IC": float("nan"), "IC025": float("nan"), "E_expected": float("nan")}
    g = float(gamma)
    E_expected = (a + b) * (a + c) / N
    ic = math.log2(((a + g) * (N + g)) / ((a + b + g) * (a + c + g)))
    ln2 = math.log(2.0)
    var = (1.0 / ln2 ** 2) * (
        (N - a) / ((a + g) * (N + g))
        + (N - a - b) / ((a + b + g) * (N + g))
        + (N - a - c) / ((a + c + g) * (N + g))
    )
    return {"IC": ic, "IC025": ic - 2.0 * math.sqrt(max(var, 0.0)),
            "E_expected": E_expected}


def bh_fdr(pvals):
    """Benjamini-Hochberg adjusted q values."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order] * n / (np.arange(n) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.clip(q, 0, 1)
    return out


def pct(n, d):
    return 0.0 if d == 0 else 100.0 * n / d


# ------------------------------------------------------------------------ db
def connect_main(db_path):
    """Open the 4 GB FAERS database read-only; never mutate it."""
    if not os.path.isfile(db_path):
        raise SystemExit("FAERS database not found: %s" % db_path)
    con = duckdb.connect(db_path, read_only=True)
    con.execute("SET memory_limit='4GB'")
    con.execute("SET threads=6")
    return con


def attach_cohort(con, cohort_db):
    """Attach a cohort database built by make_cohort.py."""
    if not os.path.isfile(cohort_db):
        raise SystemExit("cohort database not found: %s "
                         "(run make_cohort.py first)" % cohort_db)
    con.execute("ATTACH ? AS ch (READ_ONLY)", [cohort_db])


def cohort_meta(cohort_db):
    """Read the meta(key, value) table of a cohort database."""
    con = duckdb.connect(cohort_db, read_only=True)
    try:
        rows = con.execute("SELECT key, value FROM meta").fetchall()
    finally:
        con.close()
    return {k: v for k, v in rows}


# ----------------------------------------------------------------------- io
def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def write_json(path, obj):
    ensure_dir(os.path.dirname(os.path.abspath(path)))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    return path


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def slug(text):
    """Filesystem-safe short slug."""
    s = re.sub(r"[^0-9A-Za-z]+", "_", str(text)).strip("_").lower()
    return s[:40] or "drug"


def quarter_count(tag):
    """'2021Q1_2026Q3' -> 23 quarters."""
    m = re.match(r"^\s*(\d{4})Q([1-4])\s*[_-]\s*(\d{4})Q([1-4])\s*$", str(tag))
    if not m:
        return None
    y0, q0, y1, q1 = (int(x) for x in m.groups())
    return (y1 - y0) * 4 + (q1 - q0) + 1


def role_clause(role, alias="d"):
    """SQL predicate on role_cod.  role='all' -> always true."""
    role = str(role).strip().upper()
    if role in ("", "ALL", "*"):
        return "TRUE"
    codes = [c.strip() for c in re.split(r"[,+|/ ]+", role) if c.strip()]
    quoted = ", ".join("'%s'" % c.replace("'", "") for c in codes)
    return "upper(trim(%s.role_cod)) IN (%s)" % (alias, quoted)


def drug_row_filter(drug_regex, role, alias="d"):
    """SQL predicate on drug_l rows for one drug (regex + role)."""
    esc = str(drug_regex).replace("'", "''")
    return "(regexp_matches(lower(%s.drugname), '%s') AND %s)" % (
        alias, esc, role_clause(role, alias))
