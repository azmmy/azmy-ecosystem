from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TaskOutputRequest:
    task_name: str
    output_dir: str | None = None
    output_filename: str = "task_output.json"
    payload_text: str = ""
    create_if_missing: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OutputGuardCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class TaskOutputExecutionResult:
    status: str  # "completed" | "cancelled"
    decision: str  # "WRITE_TO_USER_DIR" | "CANCEL_TASK"
    cancelled: bool
    output_path: str | None = None
    checks: tuple[OutputGuardCheck, ...] = field(default_factory=tuple)


class UserOutputDestinationGate:
    """Enforces that a task only writes outputs to a user-specified directory, or cancels."""

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        clean_name = Path(filename.strip()).name
        return clean_name or "task_output.json"

    def resolve_destination(
        self, request: TaskOutputRequest
    ) -> tuple[Path | None, list[OutputGuardCheck]]:
        checks: list[OutputGuardCheck] = []
        raw_dir = request.output_dir

        if raw_dir is None or not str(raw_dir).strip():
            checks.append(
                OutputGuardCheck(
                    code="MISSING_OUTPUT_DESTINATION",
                    severity="blocking",
                    message="No output storage location provided by user; task must be cancelled.",
                )
            )
            return None, checks

        target_dir = Path(str(raw_dir).strip()).expanduser()

        if target_dir.exists() and not target_dir.is_dir():
            checks.append(
                OutputGuardCheck(
                    code="OUTPUT_PATH_NOT_DIRECTORY",
                    severity="blocking",
                    message=f"Specified output path is not a directory: {target_dir}",
                )
            )
            return None, checks

        if not target_dir.exists():
            if not request.create_if_missing:
                checks.append(
                    OutputGuardCheck(
                        code="OUTPUT_DIRECTORY_MISSING",
                        severity="blocking",
                        message=f"Output directory does not exist and creation is disabled: {target_dir}",
                    )
                )
                return None, checks
            try:
                target_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                checks.append(
                    OutputGuardCheck(
                        code="OUTPUT_DIRECTORY_CREATE_FAILED",
                        severity="blocking",
                        message=f"Failed to create output directory '{target_dir}': {exc}",
                    )
                )
                return None, checks

        filename = self._sanitize_filename(request.output_filename)
        return target_dir / filename, checks

    def execute_with_destination(
        self, request: TaskOutputRequest
    ) -> TaskOutputExecutionResult:
        if not request.task_name or not request.task_name.strip():
            raise ValueError("task_name cannot be empty")

        dest_file, checks = self.resolve_destination(request)
        if any(c.severity == "blocking" for c in checks) or dest_file is None:
            return TaskOutputExecutionResult(
                status="cancelled",
                decision="CANCEL_TASK",
                cancelled=True,
                output_path=None,
                checks=tuple(checks),
            )

        try:
            dest_file.write_text(request.payload_text, encoding="utf-8")
        except OSError as exc:
            err_check = OutputGuardCheck(
                code="OUTPUT_WRITE_FAILED",
                severity="blocking",
                message=f"Failed writing output to '{dest_file}': {exc}",
            )
            return TaskOutputExecutionResult(
                status="cancelled",
                decision="CANCEL_TASK",
                cancelled=True,
                output_path=None,
                checks=tuple([*checks, err_check]),
            )

        return TaskOutputExecutionResult(
            status="completed",
            decision="WRITE_TO_USER_DIR",
            cancelled=False,
            output_path=str(dest_file),
            checks=tuple(checks),
        )
