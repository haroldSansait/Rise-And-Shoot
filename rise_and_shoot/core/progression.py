"""
Session progression state enforcing the canonical Level Lock Rule for Rise and Shoot.

Rules (Data and Progression System.md):
- Level 1 is unlocked by default; Levels 2-5 and the Final Boss start locked.
- Clearing Level n (1..4) unlocks Level n+1.
- Clearing Level 5 unlocks the Jaredian General Final Boss.
- Progress persists across returns to Main Menu for the entire session.
"""


# ---------------------------------------------------------------------------
# Canonical Session Progression State
# ---------------------------------------------------------------------------
class ProgressionState:
    """Encapsulates the canonical Level Lock Rule in memory for the session."""

    def __init__(self) -> None:
        self.unlocked = [True, False, False, False, False]
        self.cleared = [False, False, False, False, False]
        self.boss_unlocked = False
        self.has_jareds_mask = False

    def claim_jareds_mask(self) -> None:
        """Record that the player defeated Jaredian General and claimed Jared's Mask."""
        self.has_jareds_mask = True

    def finish_level(self, n: int) -> None:
        """Mark level n (1..5) cleared and unlock level n+1 (or Boss after Level 5)."""
        if 1 <= n <= 5:
            self.cleared[n - 1] = True
            if n < 5:
                self.unlocked[n] = True  # Index n corresponds to level n + 1
            else:
                self.boss_unlocked = True  # Boss unlocks strictly after Level 5

    def can_select(self, n: int) -> bool:
        """Return True if level n (1..5) is unlocked."""
        return 1 <= n <= 5 and self.unlocked[n - 1]

    def is_cleared(self, n: int) -> bool:
        """Return True if level n (1..5) has been cleared this session."""
        return 1 <= n <= 5 and self.cleared[n - 1]

    def highest_unlocked_level(self) -> int:
        """Return the highest unlocked level (1..5)."""
        for idx in range(4, -1, -1):
            if self.unlocked[idx]:
                return idx + 1
        return 1

