"""Generate and validate the ResourceIQ V1 synthetic snapshot; never connects to SQL."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import unicodedata
from datetime import date
from pathlib import Path
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261220
VERSION = "RESOURCEIQ-V1-SYN-001"
TIMESTAMP = "2026-12-20T00:00:00Z"
ROLES = ("DATA_ANALYST", "BUSINESS_ANALYST", "BI_DEVELOPER", "DATA_ENGINEER",
         "AI_ENGINEER", "DATA_SCIENTIST", "PROJECT_MANAGER", "CONSULTANT")
CORE = ("SQL", "FABRIC_SETUP", "GENAI_KNOWLEDGE", "LLM_APP_DELIVERY")
FLOORS = dict(zip(CORE, (2, 2, 1, 2)))
SKILLS = CORE + ("FABRIC_GENERAL", "PYTHON", "POWER_BI", "DATA_MODELING", "RAG")
DOMAINS = ("INSURANCE", "RETAIL", "BANKING", "ASSET_MANAGEMENT", "GAMING", "OTHER_APPROVED")
COMPETENCIES = ("DELIVERY_OWNERSHIP", "TEAM_LEADERSHIP", "STAKEHOLDER_MANAGEMENT")
EVIDENCE_TYPES = ("SKILL", "DOMAIN", "TEAM_LEADERSHIP", "DELIVERY_OWNERSHIP", "STAKEHOLDER", "OUTCOME")
COMP_TYPES = dict(zip(COMPETENCIES, ("DELIVERY_OWNERSHIP", "TEAM_LEADERSHIP", "STAKEHOLDER")))
FIELDS = ("employee_id", "employee_name", "current_role_code", "total_experience_months",
          "skills_json", "projects_json", "domains_json", "competencies_json",
          "professional_summary", "available_capacity_pct", "availability_as_of",
          "dataset_version", "updated_at_utc")
ARRAYS = {"skills_json": ("skill_code", SKILLS, "SKILL"),
          "domains_json": ("domain_code", DOMAINS, "DOMAIN"),
          "competencies_json": ("competency_code", COMPETENCIES, COMP_TYPES)}
# Exact anchor truth from 06_Data_Specification.md, §4.
# Columns: SQL, setup, GenAI, LLM app, insurance, broad max, delivery, team, stakeholder.
U = None
ANCHORS = {
    1: (2,2,1,3,3,3,3,2,2), 2: (3,3,3,3,1,3,3,2,2),
    3: (3,2,2,2,2,3,3,3,3), 4: (2,2,1,2,2,2,U,2,2),
    5: (2,2,1,2,2,2,1,2,2), 6: (2,2,1,2,2,2,2,2,2),
    7: (2,2,1,2,2,2,2,2,2), 8: (2,2,1,2,U,1,2,2,2),
    9: (2,U,1,2,U,U,U,U,U), 10: (2,2,2,U,U,U,U,U,U),
    11: (0,2,2,2,U,U,U,U,U), 12: (2,2,U,2,U,U,U,U,U),
    13: (2,U,2,2,U,U,U,U,U), 14: (2,1,2,2,U,U,U,U,U),
}
SKILL_TEXT = {
    "SQL": ("Completed guided SQL query exercises.", "Built and validated SQL queries for the workstream.", "Owned advanced SQL query design, optimization and validation."),
    "FABRIC_SETUP": ("Completed Microsoft Fabric workspace configuration training; no applied setup is documented.", "Configured Microsoft Fabric workspaces, Lakehouses and data pipelines.", "Owned Fabric workspace, capacity and Lakehouse configuration and operational handover."),
    "FABRIC_GENERAL": ("Completed an introduction to Microsoft Fabric.", "Used an existing Fabric workspace for analytics; no workspace setup responsibility is recorded.", "Owned analytics delivery within an existing Fabric workspace."),
    "GENAI_KNOWLEDGE": ("Completed training in generative AI concepts and evaluation.", "Applied generative AI concepts to prompt and output evaluation.", "Owned generative AI design decisions, evaluation and quality review."),
    "LLM_APP_DELIVERY": ("Completed guided LLM application training.", "Built and delivered an LLM-based application with documented evaluation.", "Owned end-to-end LLM application design, delivery, validation and handover."),
    "PYTHON": ("Completed Python exercises.", "Developed Python data-processing scripts.", "Owned reusable Python pipeline design and validation."),
    "POWER_BI": ("Completed Power BI report training.", "Developed and reconciled Power BI reports.", "Owned Power BI semantic model and reporting delivery."),
    "DATA_MODELING": ("Completed dimensional modeling training.", "Built and validated dimensional models.", "Owned dimensional modeling design and reconciliation."),
    "RAG": ("Completed retrieval-augmented generation training.", "Implemented retrieval and source grounding in a RAG prototype.", "Owned retrieval architecture and evidence-grounding evaluation."),
}
COMP_TEXT = {
    "DELIVERY_OWNERSHIP": ("Contributed assigned tasks under another delivery owner.", "Owned planning and execution of a defined deliverable.", "Led end-to-end project delivery, scope, dependencies and workstream handover."),
    "TEAM_LEADERSHIP": ("Participated in team meetings and informal mentoring.", "Coordinated task allocation and dependencies for the delivery team.", "Led team delivery, work allocation, dependencies and cross-functional coordination."),
    "STAKEHOLDER_MANAGEMENT": ("Attended stakeholder requirement discussions.", "Owned stakeholder communications and requirements coordination.", "Led stakeholder alignment, scope trade-offs and escalation resolution."),
}
OPTIONAL = {
    "DATA_ANALYST": ("PYTHON", "POWER_BI", "DATA_MODELING"),
    "BUSINESS_ANALYST": ("POWER_BI", "DATA_MODELING"),
    "BI_DEVELOPER": ("POWER_BI", "DATA_MODELING"),
    "DATA_ENGINEER": ("PYTHON", "DATA_MODELING"),
    "AI_ENGINEER": ("PYTHON", "RAG"),
    "DATA_SCIENTIST": ("PYTHON", "DATA_MODELING"),
    "PROJECT_MANAGER": ("POWER_BI", "DATA_MODELING"),
    "CONSULTANT": ("PYTHON", "POWER_BI", "DATA_MODELING"),
}
DOMAIN_LABELS = {"INSURANCE": "health claims analytics", "RETAIL": "retail inventory analytics",
                 "BANKING": "payments analytics", "ASSET_MANAGEMENT": "portfolio analytics",
                 "GAMING": "player analytics", "OTHER_APPROVED": "internal analytics practice"}
FIRST = ("Aarav", "Aditi", "Arjun", "Anika", "Dev", "Diya", "Ishaan", "Kavya", "Kabir", "Meera",
         "Neel", "Nisha", "Rohan", "Riya", "Samar", "Sara", "Tara", "Varun", "Vihaan", "Zoya")
LAST = ("Sen", "Mehta", "Nair", "Rao", "Shah", "Bose", "Iyer", "Das", "Menon", "Kapoor")

def eid(n):
    return f"EMP{n:03d}"

def truth(n):
    if n in ANCHORS:
        return ANCHORS[n]
    if n <= 44:
        return (2,U,U,U,U,U,U,U,U)
    if n <= 64:
        return (2,U,1,U,U,U,U,U,U)
    if n <= 84:
        return (U,U,1,U,U,U,U,U,U)
    return (1,U,U,U,U,U,U,U,U)

def add_month(month, delta):
    year, mon = map(int, month.split("-"))
    index = year * 12 + mon - 1 + delta
    return f"{index // 12:04d}-{index % 12 + 1:02d}"

def month_index(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise ValueError(f"Invalid month: {value!r}")
    y, m = map(int, value.split("-"))
    date(y, m, 1)
    return y * 12 + m

def build_profiles():
    rng = random.Random(SEED)
    names = [f"{a} {b}" for a in FIRST for b in LAST]
    rng.shuffle(names)
    # Names are invented combinations, not copied from staff records.
    names[:3] = ["Arjun Sen", "Rahul Nair", "Priya Mehta"]
    used_names = set(names[:3])
    remaining = [n for n in names[3:] + names[:3] if n not in used_names]
    names = names[:3] + list(dict.fromkeys(remaining))
    profiles = []
    for n in range(1, 101):
        levels = truth(n)
        role = {1: "CONSULTANT", 2: "AI_ENGINEER", 3: "PROJECT_MANAGER"}.get(n)
        role = role or (rng.choice(("CONSULTANT", "PROJECT_MANAGER", "DATA_ENGINEER", "AI_ENGINEER"))
                        if n <= 8 else rng.choice(ROLES))
        months = rng.randint(72, 168) if n <= 8 or role == "PROJECT_MANAGER" else rng.randint(18, 120)
        if n <= 3:
            months = (120, 132, 144)[n-1]
        skills, domains, leadership, projects = [], [], [], []
        next_evidence = 1

        def project(domain, title, duration, offset=0):
            end = add_month("2026-11", -offset)
            p = {"project_id": f"P{len(projects)+1:03d}", "title": title,
                 "domain_code": domain, "role_code": role,
                 "start_month": add_month(end, 1-duration), "end_month": end,
                 "duration_months": duration, "evidence_items": []}
            projects.append(p)
            return p

        def evidence(p, typ, statement):
            nonlocal next_evidence
            e = f"E{next_evidence:03d}"
            next_evidence += 1
            p["evidence_items"].append({"evidence_id": e, "evidence_type": typ, "statement": statement})
            return f"PROJECT:{p['project_id']}/EVIDENCE:{e}"

        def fact(dest, key, code, level, p=None, typ=None, statement=None):
            refs = [] if level is None else [evidence(p, typ, statement)]
            status = "UNKNOWN" if level is None else "DOCUMENTED_ABSENT" if level == 0 else "DOCUMENTED"
            dest.append({key: code, "evidence_status": status, "level": level, "evidence_refs": refs})

        insurance, broad = levels[4:6]
        domain_code = "INSURANCE" if insurance is not None and insurance == broad else (
            "RETAIL" if broad is not None else "OTHER_APPROVED")
        duration = min(months, rng.randint(9, 18))
        title = {
            "INSURANCE": "Synthetic health claims analytics modernization",
            "RETAIL": "Synthetic retail inventory analytics platform",
            "OTHER_APPROVED": "Internal analytics practice and training engagement",
        }[domain_code]
        main = project(domain_code, title, duration)
        for code, level in zip(CORE, levels[:4]):
            if level is None:
                if (n, code) in {(12, "GENAI_KNOWLEDGE"), (13, "FABRIC_SETUP")}:
                    fact(skills, "skill_code", code, None)
                continue
            statement = ("Documented project history explicitly confirms no SQL development "
                         "experience; another contributor performed all SQL work."
                         if level == 0 else SKILL_TEXT[code][level-1])
            fact(skills, "skill_code", code, level, main, "SKILL", statement)
        if n == 9 or 15 <= n <= 44 or 65 <= n <= 84:
            level = 2 if n == 9 else 1
            fact(skills, "skill_code", "FABRIC_GENERAL", level, main, "SKILL", SKILL_TEXT["FABRIC_GENERAL"][level-1])
        if n == 10:
            evidence(main, "SKILL", "Completed LLM concepts training; no LLM application delivery is documented.")
        for code in rng.sample(OPTIONAL[role], rng.randint(1, len(OPTIONAL[role]))):
            level = rng.randint(1, min(3, 1 + months // 36))
            fact(skills, "skill_code", code, level, main, "SKILL", SKILL_TEXT[code][level-1])

        def domain_fact(code, level, p):
            label = DOMAIN_LABELS[code]
            statement = (f"Participated in domain walkthroughs on {label}.",
                         f"Applied domain rules and validated requirements for {label}.",
                         f"Owned domain-specific requirements, decisions and deliverable validation for {label}.")[level-1]
            fact(domains, "domain_code", code, level, p, "DOMAIN", statement)

        if broad is not None:
            domain_fact(domain_code, broad, main)
        if insurance is not None and domain_code != "INSURANCE":
            other = project("INSURANCE", "Synthetic health claims reporting workstream",
                            min(months-duration, 12), offset=duration)
            domain_fact("INSURANCE", insurance, other)
        elif n == 8:
            fact(domains, "domain_code", "INSURANCE", None)
        for code, level in zip(COMPETENCIES, levels[6:]):
            if level is None:
                if n == 4 and code == "DELIVERY_OWNERSHIP":
                    fact(leadership, "competency_code", code, None)
                continue
            fact(leadership, "competency_code", code, level, main, COMP_TYPES[code], COMP_TEXT[code][level-1])
        # Outcomes are factual synthetic deliverables, not fabricated performance percentages.
        evidence(main, "OUTCOME", "Prepared a synthetic engagement handover with validation notes.")
        # Add prior, non-overlapping engagements for richer comparisons. This is
        # context only: it does not infer additional skill or domain levels.
        elapsed = sum(pr["duration_months"] for pr in projects)
        remaining_months = months - elapsed
        if remaining_months >= 3 and (n <= 14 or rng.random() < 0.65):
            prior_domain = domain_code
            prior = project(prior_domain, f"Earlier synthetic {DOMAIN_LABELS[prior_domain]} engagement",
                            min(remaining_months, rng.randint(3, 15)), offset=elapsed)
            if role == "PROJECT_MANAGER":
                prior["role_code"] = "CONSULTANT"
            evidence(prior, "OUTCOME", "Prepared a requirements inventory and source-to-target documentation for the earlier engagement.")
        for arr, key in ((skills, "skill_code"), (domains, "domain_code"), (leadership, "competency_code")):
            arr.sort(key=lambda v: v[key])
        summary = (f"Fictional {role.replace('_', ' ').lower()} with {months} months of professional experience. "
                   f"Most recent recorded engagement: {title}. Review project evidence for specific responsibilities.")
        profiles.append(dict(zip(FIELDS, (eid(n), names[n-1], role, months, skills, projects, domains,
                                          leadership, summary, None, None, VERSION, TIMESTAMP))))
    return profiles

def require(condition, message):
    if not condition:
        raise ValueError(message)

def enum(value, choices):
    return isinstance(value, str) and value in choices

def exact(obj, keys):
    return isinstance(obj, dict) and set(obj) == set(keys)

def string(value, max_len):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= max_len and unicodedata.normalize("NFC", value) == value

def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi

def validate(profiles):
    require(isinstance(profiles, list) and len(profiles) == 100, "Exactly 100 profiles required")
    require([p.get("employee_id") for p in profiles] == [eid(i) for i in range(1, 101)], "IDs/order must be EMP001..EMP100")
    for p in profiles:
        employee = p["employee_id"]
        require(exact(p, FIELDS), f"{employee}: incorrect profile fields")
        require(string(p["employee_name"],100) and enum(p["current_role_code"], ROLES), f"{employee}: name/role")
        total = p["total_experience_months"]
        require(total is None or integer(total,0,600), f"{employee}: experience")
        require(p["professional_summary"] is None or string(p["professional_summary"],1500), f"{employee}: summary")
        require(p["available_capacity_pct"] is None and p["availability_as_of"] is None, f"{employee}: capacity deferred")
        require(p["dataset_version"] == VERSION and p["updated_at_utc"] == TIMESTAMP, f"{employee}: snapshot")
        sources = {}
        project_ids, evidence_ids = [], []
        require(isinstance(p["projects_json"], list), f"{employee}: projects not array")
        for pr in p["projects_json"]:
            require(exact(pr, ("project_id","title","domain_code","role_code","start_month","end_month","duration_months","evidence_items")), f"{employee}: project schema")
            pid = pr["project_id"]
            require(isinstance(pid,str) and re.fullmatch(r"P(?!000)\d{3}",pid), f"{employee}: project ID")
            project_ids.append(pid)
            require(string(pr["title"],150) and enum(pr["domain_code"], DOMAINS) and enum(pr["role_code"],ROLES), f"{employee}: project fields")
            start, end, duration = pr["start_month"], pr["end_month"], pr["duration_months"]
            for m in (start,end):
                if m is not None:
                    require(month_index(m) <= month_index("2026-12"), f"{employee}: future project")
            require(duration is None or integer(duration,0,600), f"{employee}: duration")
            if start is not None and end is not None:
                require(duration == month_index(end)-month_index(start)+1 and duration > 0, f"{employee}: date/duration mismatch")
            if total is not None:
                if duration is not None:
                    require(duration <= total, f"{employee}: duration exceeds experience")
                if start is not None:
                    require(month_index(start) >= month_index("2026-12")-total, f"{employee}: project outside career")
            require(isinstance(pr["evidence_items"],list) and pr["evidence_items"], f"{employee}: empty evidence items")
            ids = []
            for item in pr["evidence_items"]:
                require(exact(item, ("evidence_id","evidence_type","statement")), f"{employee}: evidence schema")
                e = item["evidence_id"]
                require(isinstance(e,str) and re.fullmatch(r"E(?!000)\d{3}",e), f"{employee}: evidence ID")
                require(enum(item["evidence_type"], EVIDENCE_TYPES) and string(item["statement"],1500), f"{employee}: evidence fields")
                ids.append(e)
                evidence_ids.append(e)
                sources[f"PROJECT:{pid}/EVIDENCE:{e}"] = (pr, item)
            require(ids == sorted(set(ids)), f"{employee}: duplicate/unsorted evidence")
        require(project_ids == sorted(set(project_ids)) and len(evidence_ids)==len(set(evidence_ids)), f"{employee}: duplicate project/evidence IDs")
        for arr, (key, choices, typ) in ARRAYS.items():
            require(isinstance(p[arr],list), f"{employee}: {arr} not array")
            codes = []
            for x in p[arr]:
                require(exact(x,(key,"evidence_status","level","evidence_refs")), f"{employee}: fact schema")
                code, status, level, refs = x[key], x["evidence_status"], x["level"], x["evidence_refs"]
                require(enum(code,choices), f"{employee}: unknown code {code}")
                codes.append(code)
                require(isinstance(refs,list) and all(isinstance(r,str) for r in refs) and refs==sorted(set(refs)), f"{employee}: invalid refs")
                if status == "UNKNOWN":
                    require(level is None and not refs, f"{employee}: unknown must have NULL/empty refs")
                elif status == "DOCUMENTED_ABSENT":
                    require(integer(level,0,0) and bool(refs), f"{employee}: absence requires level 0 + references")
                elif status == "DOCUMENTED":
                    require(integer(level,1,3) and bool(refs), f"{employee}: documented requires level 1..3 + references")
                else:
                    raise ValueError(f"{employee}: invalid status")
                for ref in refs:
                    require(ref in sources, f"{employee}: dangling reference {ref}")
                    pr, item = sources[ref]
                    require(item["evidence_type"] == (typ[code] if isinstance(typ,dict) else typ), f"{employee}: evidence type mismatch")
                    if arr == "domains_json":
                        require(pr["domain_code"] == code, f"{employee}: wrong domain evidence")
                    # The generated fixture has curated exact anchor statements;
                    # enforce the code/level mapping, not just the evidence type.
                    if status == "DOCUMENTED" and arr == "skills_json":
                        require(item["statement"] == SKILL_TEXT[code][level-1], f"{employee}: skill source mismatch")
                    if status == "DOCUMENTED" and arr == "competencies_json":
                        require(item["statement"] == COMP_TEXT[code][level-1], f"{employee}: competency source mismatch")
                    if status == "DOCUMENTED" and arr == "domains_json":
                        label = DOMAIN_LABELS[code]
                        expected_statement = (f"Participated in domain walkthroughs on {label}.",
                            f"Applied domain rules and validated requirements for {label}.",
                            f"Owned domain-specific requirements, decisions and deliverable validation for {label}.")[level-1]
                        require(item["statement"] == expected_statement, f"{employee}: domain source mismatch")
                    if status == "DOCUMENTED_ABSENT":
                        require("explicitly confirms no" in item["statement"], f"{employee}: missing explicit absence statement")
            require(codes == sorted(set(codes)), f"{employee}: duplicate/unsorted {arr}")
    return profiles

def level_of(profile, array, key, code):
    return next((x["level"] for x in profile[array] if x[key]==code), None)

def levels_of(p):
    return {c:level_of(p,"skills_json","skill_code",c) for c in CORE}

def matches(p, floors, any_of=False):
    lv = levels_of(p)
    flags = [lv[c] is not None and lv[c] >= floor for c, floor in floors.items()]
    return any(flags) if any_of else all(flags)

# Fixed reference answers transcribed independently from §4, not calculated by filtering.
def ids(a,b):
    return [eid(i) for i in range(a,b+1)]
EXPECTED = {
    "F01": ids(1,8), "F02": ids(1,10)+ids(12,64), "F03": ids(1,8)+ids(10,12),
    "F04": ids(1,11)+ids(13,14)+ids(45,84), "F05": ids(1,9)+ids(11,14),
    "F06": ids(1,64), "F07": ids(1,8)+[eid(10),eid(12)],
    "F08": ids(1,10)+ids(13,14)+ids(45,64), "F09":[eid(1)], "F10":[],
}
GOLD_SCORES = {
    "default": {"EMP003":"93.75","EMP002":"90.00","EMP001":"81.67",
                "EMP006":"64.58","EMP007":"64.58","EMP008":"59.58","EMP004":None,"EMP005":None},
    "insurance": {"EMP003":"87.50","EMP001":"86.67","EMP002":"70.00"},
    "technical": {"EMP003":"89.17","EMP002":"83.33","EMP001":"80.00"},
}
def cases(profiles):
    conditions = {
        "F01": (FLOORS,False), "F02": ({"SQL":2},False),
        "F03": ({"FABRIC_SETUP":2},False), "F04": ({"GENAI_KNOWLEDGE":1},False),
        "F05": ({"LLM_APP_DELIVERY":2},False),
        "F06": ({"SQL":2,"FABRIC_SETUP":2},True), "F07": ({"SQL":2,"FABRIC_SETUP":2},False),
        "F08": ({"SQL":2,"GENAI_KNOWLEDGE":1},False),
    }
    actual = {k:[p["employee_id"] for p in profiles if matches(p,*v)] for k,v in conditions.items()}
    actual["F09"] = [p["employee_id"] for p in profiles if matches(p,FLOORS) and level_of(p,"domains_json","domain_code","INSURANCE")==3]
    actual["F10"] = [p["employee_id"] for p in profiles if p["employee_id"] not in ids(1,8) and matches(p,FLOORS)]
    return actual

def reference_score(p, weights, target=None):
    """Test-only arithmetic cross-check; not the runtime ranking engine."""
    gates = [level_of(p,"competencies_json","competency_code",c) for c in COMPETENCIES]
    if not matches(p,FLOORS) or any(v is None or v < 2 for v in gates):
        return None
    values = [x["level"] for x in p["domains_json"] if x["level"] is not None]
    domain = (level_of(p,"domains_json","domain_code",target) if target else max(values,default=None))
    measures = [Fraction(sum(levels_of(p).values()),12), None if domain is None else Fraction(domain,3),
                *[Fraction(x,3) for x in gates]]
    if any(w and m is None for w,m in zip(weights,measures)):
        return None
    return sum((w*m for w,m in zip(weights,measures) if w),Fraction(0))

def display(score):
    return None if score is None else str((Decimal(score.numerator)/Decimal(score.denominator)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))

def validate_gold(profiles):
    require(cases(profiles)==EXPECTED, "Exact filter ID sets differ from approved reference")
    by_id = {p["employee_id"]:p for p in profiles}
    for n, p in enumerate(profiles,1):
        lv = levels_of(p)
        ins = level_of(p,"domains_json","domain_code","INSURANCE")
        broad = max((v["level"] for v in p["domains_json"] if v["level"] is not None),default=None)
        lead = tuple(level_of(p,"competencies_json","competency_code",c) for c in COMPETENCIES)
        require(tuple(lv[c] for c in CORE)+(ins,broad)+lead == truth(n), f"{eid(n)}: anchor/cohort mismatch")
        generic = level_of(p,"skills_json","skill_code","FABRIC_GENERAL")
        expected_generic = 2 if n==9 else 1 if 15<=n<=44 or 65<=n<=84 else None
        require(generic==expected_generic, f"{eid(n)}: generic Fabric cohort")
    for name, weights, target in (("default",(25,15,30,15,15),None),("insurance",(10,30,30,15,15),"INSURANCE"),("technical",(30,10,30,15,15),"INSURANCE")):
        for employee, score in GOLD_SCORES[name].items():
            require(display(reference_score(by_id[employee],weights,target))==score, f"{name}/{employee}: score mismatch")
        expected_rank = [i for i,v in GOLD_SCORES[name].items() if v is not None]
        actual_rank = sorted(expected_rank,key=lambda i:(-reference_score(by_id[i],weights,target),i))
        require(actual_rank==expected_rank, f"{name}: rank mismatch")
    for weights,target in (((25,15,30,15,15),None),((10,30,30,15,15),"INSURANCE"),((30,10,30,15,15),"INSURANCE")):
        require(reference_score(by_id["EMP006"],weights,target)==reference_score(by_id["EMP007"],weights,target), "Tie mismatch")
    require(display(reference_score(by_id["EMP008"],(40,0,30,15,15),"INSURANCE"))=="63.33", "Zero-weight unknown score")
    require(reference_score(by_id["EMP008"],(30,10,30,15,15),"INSURANCE") is None,"Unknown insurance cannot be scored")
    for i in (4,5):
        require(reference_score(by_id[eid(i)],(40,20,0,20,20),"INSURANCE") is None,"Gate must not be waived")
    return True

def canonical_row(p):
    """Top-level dictionary order; nested object keys sorted; arrays already sorted."""
    def ordered(o):
        if isinstance(o, dict):
            return {k:ordered(o[k]) for k in sorted(o)}
        if isinstance(o,list):
            return [ordered(x) for x in o]
        return o
    return json.dumps({k:ordered(p[k]) for k in FIELDS},ensure_ascii=False,separators=(",",":"))

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def manifest(profiles):
    hashes = {p["employee_id"]:sha(canonical_row(p)) for p in profiles}
    return {"dataset_version":VERSION,"seed":SEED,"updated_at_utc":TIMESTAMP,
            "employee_count":len(profiles),"row_hashes":hashes,
            "snapshot_sha256":sha("\n".join(canonical_row(p) for p in profiles)),
            "expected_filter_counts":{k:len(v) for k,v in EXPECTED.items()},
            "expected_filter_ids":EXPECTED,"expected_score_display":GOLD_SCORES,
            "cohorts":{"anchors":ids(1,14),"sql_generic_fabric":ids(15,44),
                       "sql_genai":ids(45,64),"genai_generic_fabric":ids(65,84),
                       "sql_training":ids(85,100)},
            "context_gold_file":"tests/fixtures/context_gold.json",
            "retrieval_probe_file":"tests/fixtures/retrieval_probes.json",
            "fixture_review_status":"generated_and_checked_offline_owner_review_pending"}

TABLE_FIELDS = {
    "emp_master":tuple(k for k in FIELDS if k not in ARRAYS and k!="projects_json"),
    "emp_projects":("employee_id","project_id","title","domain_code","role_code","start_month","end_month","duration_months"),
    "emp_project_evidence":("employee_id","project_id","evidence_id","evidence_type","statement"),
    "emp_skills":("employee_id","skill_code","evidence_status","level"),
    "emp_domains":("employee_id","domain_code","evidence_status","level"),
    "emp_leadership":("employee_id","competency_code","evidence_status","level"),
    "emp_skill_evidence":("employee_id","skill_code","project_id","evidence_id"),
    "emp_domain_evidence":("employee_id","domain_code","project_id","evidence_id"),
    "emp_leadership_evidence":("employee_id","competency_code","project_id","evidence_id"),
}
def relational_rows(profiles):
    tables={t:[] for t in TABLE_FIELDS}
    for p in profiles:
        employee=p["employee_id"]
        tables["emp_master"].append({k:p[k] for k in TABLE_FIELDS["emp_master"]})
        for pr in p["projects_json"]:
            tables["emp_projects"].append({"employee_id":employee,**{k:pr[k] for k in TABLE_FIELDS["emp_projects"] if k!="employee_id"}})
            for item in pr["evidence_items"]:
                tables["emp_project_evidence"].append({"employee_id":employee,"project_id":pr["project_id"],**item})
        for arr,table,link,key in (("skills_json","emp_skills","emp_skill_evidence","skill_code"),
                                   ("domains_json","emp_domains","emp_domain_evidence","domain_code"),
                                   ("competencies_json","emp_leadership","emp_leadership_evidence","competency_code")):
            for x in p[arr]:
                tables[table].append({"employee_id":employee,**{k:x[k] for k in (key,"evidence_status","level")}})
                for ref in x["evidence_refs"]:
                    project_id,evidence_id=re.fullmatch(r"PROJECT:(P\d{3})/EVIDENCE:(E\d{3})",ref).groups()
                    tables[link].append({"employee_id":employee,key:x[key],"project_id":project_id,"evidence_id":evidence_id})
    return tables

def write_json(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def export(profiles,output):
    validate(profiles)
    validate_gold(profiles)
    output.mkdir(parents=True,exist_ok=True)
    # Human-readable export; canonical compact representation used solely for hashes.
    write_json(output/"employees.json",profiles)
    write_json(output/"manifest.json",manifest(profiles))
    tables=relational_rows(profiles)
    for table,rows in tables.items():
        with (output/f"{table}.csv").open("w",encoding="utf-8-sig",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=TABLE_FIELDS[table])
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps({table:len(rows) for table,rows in tables.items()},indent=2))
    print("Snapshot SHA-256:",manifest(profiles)["snapshot_sha256"])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"data"/"synthetic")
    args=parser.parse_args()
    export(build_profiles(),args.output_dir)
    print("Generation and offline fixture validation passed. No SQL writes performed.")

if __name__=="__main__":
    main()
