import datetime
import time
from typing import Any

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


class StoryProgress:
    """Tracks the progress of a single story through all phases of the pipeline."""

    def __init__(self, story_id: int, title: str) -> None:
        self.id = story_id
        self.title = title
        self.scrape_status = "Pending"
        self.comments_status = "Pending"
        self.summary_status = "Pending"
        self.script_status = "Pending"
        self.audio_status = "Pending"
        self.compress_status = "Pending"
        self.delivery_status = "Pending"


class PipelineTracker:
    """Manages the real-time CLI dashboard using the rich library."""

    def __init__(self, story_count: int) -> None:
        self.story_count = story_count
        self.stories: dict[int, StoryProgress] = {}
        self.roundup = StoryProgress(0, "Weekly Roundup")
        self.start_time = time.time()
        self.logs: list[str] = []
        self.max_logs = 8
        self.console = Console()
        self.live: Live | None = None

    def set_stories(self, stories: list[Any]) -> None:
        """Initializes the stories to be tracked."""
        for s in stories:
            self.stories[s.id] = StoryProgress(s.id, s.title)

    def update_status(self, story_id: int, phase: str, status: str) -> None:
        """Updates the status of a specific phase for a given story."""
        if story_id in self.stories:
            setattr(self.stories[story_id], f"{phase}_status", status)
            if self.live:
                self.live.update(self.generate_layout())

    def update_roundup_status(self, phase: str, status: str) -> None:
        """Updates the status of a specific phase for the weekly roundup."""
        setattr(self.roundup, f"{phase}_status", status)
        if self.live:
            self.live.update(self.generate_layout())

    def add_log(self, message: str, level: str) -> None:
        """Adds a log message to the log display buffer."""
        color = "white"
        if level == "WARNING":
            color = "yellow"
        elif level == "ERROR":
            color = "red"
        elif level in ("CRITICAL", "FATAL"):
            color = "bold red"
        elif level == "DEBUG":
            color = "cyan"

        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        # Escape raw logging content to prevent breaking rich's markup system
        escaped_msg = escape(message)
        self.logs.append(f"[{color}]{timestamp} [{level}] {escaped_msg}[/]")
        if len(self.logs) > self.max_logs:
            self.logs.pop(0)
        if self.live:
            self.live.update(self.generate_layout())

    def generate_table(self) -> Table:
        """Generates the live table containing progress of all items."""
        table = Table(
            show_header=True,
            header_style="bold magenta",
            expand=True,
        )
        table.add_column("Story Title", style="cyan", ratio=3)
        table.add_column("Scrape / Comments", justify="center", ratio=2)
        table.add_column("Summary / Script", justify="center", ratio=2)
        table.add_column("Audio (TTS)", justify="center", ratio=2)
        table.add_column("MP3 & Deliver", justify="center", ratio=2)

        def get_styled_status(val: str) -> str:
            if "✅" in val:
                return f"[green]{val}[/]"
            if "❌" in val:
                return f"[red]{val}[/]"
            if "Pending" in val:
                return f"[grey50]{val}[/]"
            if any(
                p in val
                for p in (
                    "Generating",
                    "Synthesizing",
                    "Scraping",
                    "Compressing",
                    "Delivering",
                    "Fetching",
                )
            ):
                return f"[bold yellow]{val}[/]"
            if "➖" in val:
                return f"[grey50]{val}[/]"
            return val

        # Populate individual stories
        for s in self.stories.values():
            scrape_styled = get_styled_status(s.scrape_status)
            comments_styled = get_styled_status(s.comments_status)
            col_scrape = f"{scrape_styled} / {comments_styled}"

            summary_styled = get_styled_status(s.summary_status)
            script_styled = get_styled_status(s.script_status)
            col_summary = f"{summary_styled} / {script_styled}"

            col_audio = get_styled_status(s.audio_status)

            compress_styled = get_styled_status(s.compress_status)
            delivery_styled = get_styled_status(s.delivery_status)
            col_mp3 = f"{compress_styled} / {delivery_styled}"

            title = s.title
            table.add_row(title, col_scrape, col_summary, col_audio, col_mp3)

        table.add_section()

        # Add Weekly Roundup Row
        col_scrape_roundup = "[grey50]- / -[/]"
        col_summary_roundup = (
            f"[grey50]-[/] / {get_styled_status(self.roundup.script_status)}"
        )
        col_audio_roundup = get_styled_status(self.roundup.audio_status)
        compress_styled = get_styled_status(self.roundup.compress_status)
        delivery_styled = get_styled_status(self.roundup.delivery_status)
        col_mp3_roundup = f"{compress_styled} / {delivery_styled}"

        table.add_row(
            "[bold white]Weekly Roundup[/]",
            col_scrape_roundup,
            col_summary_roundup,
            col_audio_roundup,
            col_mp3_roundup,
        )

        return table

    def generate_layout(self) -> Layout:
        """Assembles the complete layout (header, table, console)."""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=11),
        )

        # Elapsed calculation
        elapsed = time.time() - self.start_time
        elapsed_str = f"{int(elapsed // 60)}m {int(elapsed % 60)}s"

        elapsed_text = f"Elapsed Time: {elapsed_str}"
        header_text = Text(
            f"HackerNews Podcast Agent  |  "
            f"Stories to Process: {self.story_count}  |  "
            f"{elapsed_text}",
            style="bold white",
            justify="center",
        )
        layout["header"].update(Panel(header_text, style="bold cyan"))

        # Table body
        layout["body"].update(self.generate_table())

        # Logs panel
        from pathlib import Path

        from src.utils.logger import get_active_log_file_path

        log_file = get_active_log_file_path()
        if log_file:
            try:
                display_path = str(Path(log_file).relative_to(Path.cwd()))
            except ValueError:
                display_path = str(Path(log_file).name)
        else:
            display_path = "output/pipeline.log"

        log_content = "\n".join(self.logs)
        layout["footer"].update(
            Panel(
                Text.from_markup(log_content),
                title=f"Console Output ({display_path})",
                style="grey50",
            )
        )

        return layout

    def start(self) -> None:
        """Starts the Live display context manager."""
        self.live = Live(
            self.generate_layout(), console=self.console, refresh_per_second=4
        )
        self.live.start()

    def stop(self) -> None:
        """Stops the Live display context manager."""
        if self.live:
            self.live.stop()
