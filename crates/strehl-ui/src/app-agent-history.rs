//! An agent's command on a photograph with a history (build step P2, part b):
//! it is signed, and it is told what came of it.
use super::*;
use crate::agent_interface::{AgentReply, IncomingRequest};
use crate::edit_workspace::history::{AGENT_WAITS, Signer};
use strehl_edit::history::Author;

/// What a command without an author is told.
pub(crate) const SIGN: &str = "This desktop keeps a history of the photograph, so a command says whose it is. Put \
     \"author\" beside \"command\" in the request, with a name of your own that you keep, such as \
     \"light agent\"; and \"why\", a sentence for whoever comes next. Nothing was done";

impl StrehlApp {
    /// Whose command this is. Refused without a name, and where it would export
    /// what lies beyond a limit of the person's.
    pub(in crate::app) fn agent_signs(
        &self,
        command: &AgentCommand,
        author: Option<String>,
        why: Option<String>,
    ) -> Result<Signer, String> {
        let author = author.ok_or(SIGN)?;
        let history = &self.editor.history;
        let undoes = matches!(command, AgentCommand::Undo {} | AgentCommand::Redo {});
        if undoes && !history.is_open() {
            let why = history.why_not.as_deref().unwrap_or("None is open");
            return Err(format!(
                "Without this photograph's history nobody can say which step is yours, so \
                 undo and redo are the person's alone. Nothing was done. {why}"
            ));
        }
        if let Some(before) = history.waits_of(author.trim()) {
            return Err(format!(
                "Your {before} from before still waits for the history file, which another \
                 program holds. It is done when the file is free. This one was not done. \
                 history.waiting in a snapshot is empty once nothing waits"
            ));
        }
        let exports = exports(command);
        if let Some(why) = history
            .offers_nothing(self.editor.path.as_deref())
            .filter(|_| exports)
        {
            return Err(format!(
                "The person may have set a limit in this photograph's history, and it cannot \
                 be read. Nothing was exported. {why}"
            ));
        }
        if exports && history.stand().is_some_and(|s| s.picture_gone) {
            return Err(
                "A step of the merge is taken back, and the master before it is gone: the picture \
                 is not what the steps say. Nothing was exported"
                    .into(),
            );
        }
        if let Some(why) = self.editor.without_its_linear_master().filter(|_| exports) {
            return Err(why);
        }
        let beyond = history.stand().map(|s| s.beyond.as_slice());
        if let Some(beyond) = beyond.filter(|b| exports && !b.is_empty()) {
            let steps: Vec<String> = beyond.iter().map(u64::to_string).collect();
            return Err(format!(
                "The person set a limit, and of the steps that are on these lie beyond it: {}. \
                 Switch them off with switch_step, or ask the person to lift the limit. Nothing \
                 was exported",
                steps.join(", ")
            ));
        }
        Ok(Signer {
            author: Author::agent(author.trim()),
            why: why.unwrap_or_default(),
            command: name_of(command),
        })
    }

    /// The next request to run now. While a command waits for the history, and
    /// while an export waits for what stands to be shown, those that only read are
    /// answered and the others keep their order.
    pub(in crate::app) fn next_agent_request(&mut self) -> Option<IncomingRequest> {
        let export_waits = self.agent.export.as_ref().is_some_and(|export| {
            self.not_shown_yet() && self.export_may_wait() && !export.is_expired()
        });
        if !export_waits && let Some(export) = self.agent.export.take() {
            return Some(export);
        }
        let waits = self.agent.waits.is_some() || export_waits;
        while !waits && let Some(held) = self.agent.held.pop_front() {
            if !held.is_expired() {
                return Some(held);
            }
            held.reply(AgentReply::error(
                "The commands before this one took too long. Nothing was done; look again",
            ));
        }
        loop {
            let next = self.agent.bridge.as_ref()?.try_next()?;
            if !waits || next.request.command.is_read_only() {
                return Some(next);
            }
            self.agent.held.push_back(next);
        }
    }

    /// What stands is not in the picture. A step of the merge opens the photograph
    /// again, on another master.
    fn not_shown_yet(&self) -> bool {
        self.editor.history.is_behind()
            || self.editor.loading.is_some()
            || (self.editor.history.on && self.editor.lacks_a_layer_on_disk().is_some())
    }

    fn export_may_wait(&self) -> bool {
        let since = self.agent.export_since;
        since.is_none_or(|since| since.elapsed() < AGENT_WAITS)
    }

    /// An export waits, for at most as long as a command, until what an agent did
    /// before is in the picture. `None`: it waits, and comes again.
    pub(in crate::app) fn export_when_shown(
        &mut self,
        incoming: IncomingRequest,
    ) -> Option<IncomingRequest> {
        let exports = exports(&incoming.request.command);
        if !exports || !self.not_shown_yet() {
            self.agent.export_since = None;
            return Some(incoming);
        }
        self.agent.export_since.get_or_insert_with(Instant::now);
        if self.export_may_wait() && !incoming.is_expired() {
            self.agent.export = Some(incoming);
            return None;
        }
        self.agent.export_since = None;
        incoming.reply(AgentReply::error(
            "A hand is at work on this photograph, and the last steps are not in the picture \
             yet. Nothing was exported; look again",
        ));
        None
    }

    /// The command has run. What it changed is signed and asked of the history,
    /// and its answer comes in a later frame.
    pub(in crate::app) fn waits_for_the_history(&mut self, from: u64) -> Option<(u64, u64)> {
        let signer = self.editor.history.signer.clone();
        self.editor.work_came_in();
        let to = self.editor.history.asked();
        if to > from
            && let Some(signer) = signer
        {
            let link = &mut self.editor.history;
            link.waits_for(signer.author.name, signer.command);
        }
        (to > from).then_some((from, to))
    }

    /// What came of a command: its step is on disk, or a refusal is its answer.
    /// `None` while nobody knows.
    pub(in crate::app) fn answered_by_the_history(
        &self,
        (from, to): (u64, u64),
        since: Instant,
    ) -> Option<Result<(), String>> {
        let busy = self.editor.pending_edit.is_some() || self.editor.drag.is_some();
        let told = self.editor.history.answer(from, to, busy);
        told.or_else(|| {
            (since.elapsed() > AGENT_WAITS).then(|| {
                Err(
                    "The history file is busy, and this still waits for it. Do not send it \
                     again: it is done when the file is free. A fresh snapshot names it in \
                     history.waiting until then"
                        .into(),
                )
            })
        })
    }

    /// Answer the command that waited, once it is known what came of it.
    pub(in crate::app) fn answer_the_waiting(&mut self, ctx: &egui::Context) {
        let Some(waiting) = self.agent.waits.take() else {
            return;
        };
        match self.answered_by_the_history(waiting.asks, waiting.since) {
            None => self.agent.waits = Some(waiting),
            Some(told) => {
                let result = told.map_err(anyhow::Error::msg).map(|()| waiting.data);
                self.agent_reply(ctx, waiting.incoming, waiting.description, true, result);
            }
        }
    }
}

/// A command that waits for the history's answer.
pub(in crate::app) struct Waiting {
    pub incoming: IncomingRequest,
    pub description: String,
    pub data: Value,
    pub asks: (u64, u64),
    pub since: Instant,
}

/// A command by its name, as whoever sent it wrote it.
fn name_of(command: &AgentCommand) -> String {
    let said = serde_json::to_value(command).ok();
    let name = said.and_then(|c| Some(c["operation"].as_str()?.to_owned()));
    name.unwrap_or_else(|| "command".into())
}

fn exports(command: &AgentCommand) -> bool {
    matches!(
        command,
        AgentCommand::Export { .. } | AgentCommand::ExportTickedPresets {}
    )
}
