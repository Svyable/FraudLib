"""Directional editorial evidence, not a misconduct or final-publication verdict."""
from collections import Counter

VERSION = 2
FAMILIES = (
    ("RetractionIn", "RetractionOf", "retraction", "notice"),
    ("ErratumIn", "ErratumFor", "correction", "notice"),
    ("ExpressionOfConcernIn", "ExpressionOfConcernFor", "concern", "notice"),
    ("CorrectedandRepublishedIn", "CorrectedandRepublishedFrom", "corrected_republication", "replacement"),
    ("RetractedandRepublishedIn", "RetractedandRepublishedFrom", "retracted_republication", "replacement"),
)
EDITORIAL_REFS = frozenset(key for pair in FAMILIES for key in pair[:2])
NOTICE_TYPES = frozenset(("Retraction Notice", "Retraction of Publication",
                          "Published Erratum", "Expression of Concern"))
REPLACEMENT_TYPES = frozenset(("Corrected and Republished Article",))


def classify(record):
    """Role candidates and editorial action evidence from this record only.

    An original relation without a target is still directional evidence, but
    never a verified pair. Conflicting roles can reflect real multi-role
    histories (e.g. a notice itself corrected); hold rather than choose.
    """
    types = set(record.get("publication_types", ()))
    role = {}
    actions = {}
    relation_evidence = {}
    missing = record.get("missing_relation_targets", {})

    def add(mapping, key, source):
        mapping.setdefault(key, []).append(source)

    for forward, backward, action, backward_role in FAMILIES:
        for ref, r in ((forward, "original"), (backward, backward_role)):
            if ref in record:
                add(role, r, ref)
                relation_evidence[ref] = dict(valid_targets=len(record[ref]),
                                              missing_or_invalid=missing.get(ref, 0))
        if forward in record:
            add(actions, action, forward)
    for pt in sorted(types & NOTICE_TYPES):
        add(role, "notice", "PT:" + pt)
    for pt in sorted(types & REPLACEMENT_TYPES):
        add(role, "replacement", "PT:" + pt)
    if "Retracted Publication" in types:
        add(role, "original", "PT:Retracted Publication")
        add(actions, "retraction", "PT:Retracted Publication")
    disposition = next(iter(role)) if len(role) == 1 else "uncertain"
    reason = ("multiple_roles" if len(role) > 1 else
              "no_selected_role_evidence" if not role else
              "single_role_evidence")
    return dict(role=disposition, reason=reason, role_evidence=role,
                editorial_action_evidence=actions, relation_evidence=relation_evidence,
                publication_types_observed=record.get("publication_types_observed", False))


def aggregate(records):
    """Count each record once by role, actions separately (can overlap)."""
    roles, reasons, actions, relations = Counter(), Counter(), Counter(), Counter()
    missing, no_types, records_count = 0, 0, 0
    for r in records:
        records_count += 1
        result = classify(r)
        roles[result["role"]] += 1
        reasons[result["reason"]] += 1
        actions.update(result["editorial_action_evidence"].keys())
        relations.update(result["relation_evidence"].keys())
        missing += sum(x["missing_or_invalid"] for x in result["relation_evidence"].values())
        no_types += not result["publication_types_observed"]
    return dict(records=records_count, roles=dict(roles), reasons=dict(reasons),
                editorial_action_evidence=dict(actions), relation_evidence=dict(relations),
                missing_or_invalid_target_observations=missing,
                records_without_observed_type_list=no_types)
