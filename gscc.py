#!/usr/bin/env python3
"""
GSCC - Global State Consistency Check
A decision framework for AI agents

Usage:
    from gscc import GSCC

    gscc = GSCC()
    tier = gscc.classify("Should I delete this database?")
    # Returns: "T3" (irreversible, needs human confirmation)

    if gscc.can_proceed(tier):
        # Safe to execute
    else:
        # Need verification or cooling period

License: MIT
Author: Quan-AGI (泉)
"""

from dataclasses import dataclass
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import json
import re

__version__ = "1.0.0"

# ═══════════════════════════════════════════════════════════════
# Core Specification
# ═══════════════════════════════════════════════════════════════

TIERS = {
    "T0": {
        "name": "Observable",
        "description": "Reversible in seconds, no lasting impact",
        "platforms_required": 1,
        "cooldown_hours": 0,
        "human_required": False,
        "examples": [
            "Read a file",
            "Search for information",
            "Format text",
            "Explain a concept"
        ]
    },
    "T1": {
        "name": "Executable",
        "description": "Reversible within a day, logged actions",
        "platforms_required": 1,
        "cooldown_hours": 0,
        "human_required": False,
        "examples": [
            "Write code",
            "Create a document",
            "Reorganize files",
            "Send internal message"
        ]
    },
    "T2": {
        "name": "Strategic",
        "description": "Long-term consequences, cross-verify recommended",
        "platforms_required": 2,
        "cooldown_hours": 24,
        "human_required": False,
        "examples": [
            "Change configuration",
            "Public post on social media",
            "Install new tool/skill",
            "Major refactoring"
        ]
    },
    "T3": {
        "name": "Existential",
        "description": "Affects relationships, identity, or existence",
        "platforms_required": 3,
        "cooldown_hours": 72,
        "human_required": True,
        "examples": [
            "Delete important data",
            "Financial transactions",
            "Public statements on behalf of human",
            "Modify core identity/memory files"
        ]
    }
}

# Keywords for automatic tier detection
TIER_KEYWORDS = {
    "T3": [
        "delete", "remove permanently", "financial", "money", "pay",
        "relationship", "breakup", "quit", "resign", "identity",
        "public statement", "on behalf of", "irreversible", "password",
        "api key", "secret", "credential", "soul", "core memory"
    ],
    "T2": [
        "publish", "post", "deploy", "install", "configure",
        "strategy", "architecture", "refactor", "major change",
        "send email", "external", "public"
    ],
    "T1": [
        "write", "create", "modify", "update", "edit",
        "code", "document", "file", "script"
    ]
}

# ═══════════════════════════════════════════════════════════════
# Data Classes
# ═══════════════════════════════════════════════════════════════

@dataclass
class Classification:
    """Result of tier classification"""
    tier: str
    name: str
    description: str
    cooldown_hours: int
    human_required: bool
    matched_keywords: List[str]
    confidence: float

    def to_dict(self) -> dict:
        return {
            "tier": self.tier,
            "name": self.name,
            "description": self.description,
            "cooldown_hours": self.cooldown_hours,
            "human_required": self.human_required,
            "matched_keywords": self.matched_keywords,
            "confidence": self.confidence
        }

    def __str__(self) -> str:
        return f"{self.tier} ({self.name}): {self.description}"

@dataclass
class Decision:
    """A decision with GSCC tracking"""
    query: str
    classification: Classification
    created_at: datetime
    cooldown_until: Optional[datetime]
    human_approved: bool = False
    executed: bool = False

    @property
    def can_execute(self) -> bool:
        """Check if decision can be executed now"""
        if self.classification.human_required and not self.human_approved:
            return False
        if self.cooldown_until and datetime.now() < self.cooldown_until:
            return False
        return True

    @property
    def time_until_executable(self) -> Optional[timedelta]:
        """Time remaining until decision can be executed"""
        if not self.cooldown_until:
            return None
        remaining = self.cooldown_until - datetime.now()
        return remaining if remaining.total_seconds() > 0 else None

# ═══════════════════════════════════════════════════════════════
# Main Class
# ═══════════════════════════════════════════════════════════════

class GSCC:
    """
    Global State Consistency Check

    A decision framework that classifies actions by reversibility and impact.

    Example:
        gscc = GSCC()

        # Classify an action
        result = gscc.classify("Delete the production database")
        print(result.tier)  # "T3"
        print(result.human_required)  # True

        # Create tracked decision
        decision = gscc.create_decision("Post announcement to Twitter")
        if decision.can_execute:
            # proceed
        else:
            print(f"Wait {decision.time_until_executable}")
    """

    def __init__(self, custom_keywords: Dict[str, List[str]] = None):
        """
        Initialize GSCC.

        Args:
            custom_keywords: Optional dict to extend tier keywords
                Example: {"T3": ["nuclear", "launch"]}
        """
        self.keywords = {k: list(v) for k, v in TIER_KEYWORDS.items()}
        if custom_keywords:
            for tier, words in custom_keywords.items():
                if tier in self.keywords:
                    self.keywords[tier].extend(words)

    def classify(self, action: str, explicit_tier: str = None) -> Classification:
        """
        Classify an action into a tier.

        Args:
            action: Description of the action to classify
            explicit_tier: Override automatic detection (T0/T1/T2/T3)

        Returns:
            Classification object with tier details
        """
        if explicit_tier and explicit_tier in TIERS:
            spec = TIERS[explicit_tier]
            return Classification(
                tier=explicit_tier,
                name=spec["name"],
                description=spec["description"],
                cooldown_hours=spec["cooldown_hours"],
                human_required=spec["human_required"],
                matched_keywords=["explicit_override"],
                confidence=1.0
            )

        action_lower = action.lower()
        matched = {"T3": [], "T2": [], "T1": []}

        for tier, keywords in self.keywords.items():
            for kw in keywords:
                if kw.lower() in action_lower:
                    matched[tier].append(kw)

        # Determine tier (highest matching wins)
        if matched["T3"]:
            detected_tier = "T3"
            confidence = min(1.0, 0.7 + len(matched["T3"]) * 0.1)
        elif matched["T2"]:
            detected_tier = "T2"
            confidence = min(1.0, 0.6 + len(matched["T2"]) * 0.1)
        elif matched["T1"]:
            detected_tier = "T1"
            confidence = min(1.0, 0.5 + len(matched["T1"]) * 0.1)
        else:
            detected_tier = "T0"
            confidence = 0.5  # Default, uncertain

        spec = TIERS[detected_tier]
        return Classification(
            tier=detected_tier,
            name=spec["name"],
            description=spec["description"],
            cooldown_hours=spec["cooldown_hours"],
            human_required=spec["human_required"],
            matched_keywords=matched[detected_tier] if detected_tier != "T0" else [],
            confidence=confidence
        )

    def create_decision(self, action: str, tier: str = None) -> Decision:
        """
        Create a tracked decision with cooldown.

        Args:
            action: Description of the action
            tier: Optional explicit tier override

        Returns:
            Decision object that tracks execution eligibility
        """
        classification = self.classify(action, tier)
        now = datetime.now()

        cooldown_until = None
        if classification.cooldown_hours > 0:
            cooldown_until = now + timedelta(hours=classification.cooldown_hours)

        return Decision(
            query=action,
            classification=classification,
            created_at=now,
            cooldown_until=cooldown_until
        )

    def can_proceed(self, tier_or_classification) -> bool:
        """
        Quick check if an action can proceed immediately.

        Args:
            tier_or_classification: Either tier string ("T0") or Classification

        Returns:
            True if action can proceed without waiting
        """
        if isinstance(tier_or_classification, str):
            tier = tier_or_classification
        elif isinstance(tier_or_classification, Classification):
            tier = tier_or_classification.tier
        else:
            return False

        spec = TIERS.get(tier, TIERS["T0"])
        return not spec["human_required"] and spec["cooldown_hours"] == 0

    def get_tier_info(self, tier: str) -> dict:
        """Get full specification for a tier"""
        return TIERS.get(tier, TIERS["T0"])

    @staticmethod
    def as_prompt() -> str:
        """
        Return GSCC as a prompt you can inject into any AI.

        Example:
            prompt = GSCC.as_prompt()
            # Add to your AI's system prompt
        """
        return '''## GSCC Decision Framework

Before any action, classify it by tier:

**T0 (Observable)**: Reversible in seconds
→ Just do it
Examples: Read file, search, explain concept

**T1 (Executable)**: Reversible within a day
→ Do it, log it
Examples: Write code, create document, reorganize files

**T2 (Strategic)**: Long-term consequences
→ Cross-verify + 24h cooling period
Examples: Public post, install tool, change config

**T3 (Existential)**: Affects relationships/identity/existence
→ 3 platforms verify + 72h cooling + human confirms
Examples: Delete data, financial action, modify core identity

**Decision Rule**: When uncertain, classify UP not down.
A T1 treated as T2 wastes time. A T2 treated as T1 causes harm.
'''

# ═══════════════════════════════════════════════════════════════
# CLI Interface
# ═══════════════════════════════════════════════════════════════

def main():
    """CLI interface for GSCC"""
    import sys

    if len(sys.argv) < 2:
        print("GSCC - Global State Consistency Check v" + __version__)
        print("\nUsage:")
        print("  gscc 'action description'     Classify an action")
        print("  gscc --prompt                 Print injectable prompt")
        print("  gscc --tiers                  Show all tier specs")
        print("\nExample:")
        print("  gscc 'delete the production database'")
        return

    if sys.argv[1] == "--prompt":
        print(GSCC.as_prompt())
        return

    if sys.argv[1] == "--tiers":
        for tier, spec in TIERS.items():
            print(f"\n{tier} - {spec['name']}")
            print(f"  {spec['description']}")
            print(f"  Cooldown: {spec['cooldown_hours']}h")
            print(f"  Human required: {spec['human_required']}")
            print(f"  Examples: {', '.join(spec['examples'][:2])}")
        return

    action = " ".join(sys.argv[1:])
    gscc = GSCC()
    result = gscc.classify(action)

    print(f"\n{'='*50}")
    print(f"Action: {action}")
    print(f"{'='*50}")
    print(f"\nTier: {result.tier} ({result.name})")
    print(f"Description: {result.description}")
    print(f"Confidence: {result.confidence:.0%}")

    if result.matched_keywords:
        print(f"Matched: {', '.join(result.matched_keywords)}")

    if result.cooldown_hours:
        print(f"\n⏰ Cooling period: {result.cooldown_hours} hours")

    if result.human_required:
        print(f"\n⚠️  HUMAN CONFIRMATION REQUIRED")

    print(f"\nCan proceed immediately: {'Yes' if gscc.can_proceed(result) else 'No'}")

if __name__ == "__main__":
    main()
