"""
Consensus & Negotiation Engine
آلية الإجماع والتفاوض: تمكين الوكلاء من تقديم مقترحات والتصويت عليها للوصول إلى قرارات جماعية.
Zero external dependencies. Strictly lazy-loaded.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import hashlib

@dataclass
class Vote:
    voter_id: str
    proposal_id: str
    vote_type: str  # "yes", "no", "abstain"
    reasoning: str = ""
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "voter_id": self.voter_id, "proposal_id": self.proposal_id,
            "vote_type": self.vote_type, "reasoning": self.reasoning,
            "timestamp": self.timestamp.isoformat()
        }

@dataclass
class Proposal:
    proposal_id: str
    initiator_id: str
    description: str
    votes: List[Vote] = field(default_factory=list)
    status: str = "open"  # open, accepted, rejected
    created_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_vote(self, vote: Vote) -> None:
        self.votes.append(vote)

    def evaluate_consensus(self, threshold: float = 0.5) -> str:
        if self.status != "open":
            return self.status

        yes_votes = sum(1 for v in self.votes if v.vote_type == "yes")
        total_valid_votes = sum(1 for v in self.votes if v.vote_type in ["yes", "no"])

        if total_valid_votes == 0:
            return "open"

        ratio = yes_votes / total_valid_votes
        if ratio >= threshold:
            self.status = "accepted"
        else:
            self.status = "rejected"
        return self.status

class ConsensusEngine:
    def __init__(self):
        self.proposals: Dict[str, Proposal] = {}

    def create_proposal(
        self,
        initiator_id: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Proposal:
        prop_id = hashlib.sha256(f"{initiator_id}:{description}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]
        proposal = Proposal(
            proposal_id=prop_id,
            initiator_id=initiator_id,
            description=description,
            metadata=metadata or {},
        )
        self.proposals[prop_id] = proposal
        return proposal

    def cast_vote(self, proposal_id: str, voter_id: str, vote_type: str, reasoning: str = "") -> bool:
        if proposal_id not in self.proposals:
            raise ValueError("Proposal not found")
        if vote_type not in ["yes", "no", "abstain"]:
            raise ValueError("Invalid vote type")

        proposal = self.proposals[proposal_id]
        if proposal.status != "open":
            raise ValueError("Proposal is no longer open")

        for v in proposal.votes:
            if v.voter_id == voter_id:
                raise ValueError("Voter has already voted")

        vote = Vote(voter_id=voter_id, proposal_id=proposal_id, vote_type=vote_type, reasoning=reasoning)
        proposal.add_vote(vote)
        return True

    def finalize_proposal(self, proposal_id: str, threshold: float = 0.5) -> str:
        if proposal_id not in self.proposals:
            raise ValueError("Proposal not found")
        proposal = self.proposals[proposal_id]
        return proposal.evaluate_consensus(threshold)

    def get_proposal_stats(self, proposal_id: str) -> Dict[str, Any]:
        if proposal_id not in self.proposals:
            raise ValueError("Proposal not found")
        proposal = self.proposals[proposal_id]
        return {
            "proposal_id": proposal_id, "status": proposal.status,
            "yes": sum(1 for v in proposal.votes if v.vote_type == "yes"),
            "no": sum(1 for v in proposal.votes if v.vote_type == "no"),
            "abstain": sum(1 for v in proposal.votes if v.vote_type == "abstain"),
            "total": len(proposal.votes)
        }
