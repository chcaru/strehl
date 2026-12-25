//! An agent's command on a photograph with a history (build step P2, part b):
//! it is signed, and it is told what came of it.
use super::*;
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
        let exports = matches!(
            command,
            AgentCommand::Export { .. } | AgentCommand::ExportTickedPresets {}
        );
        if let Some(why) = history
            .offers_nothing(self.editor.path.as_deref())
            .filter(|_| exports)
        {
            return Err(format!(
                "The person may have set a limit in this photograph's history, and it cannot \
                 be read. Nothing was exported. {why}"
            ));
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
        })
    }

    /// The command has run: its step is signed and on disk, or the picture is
    /// back at what stands and the refusal is its answer.
    pub(in crate::app) fn answered_by_the_history(
        &mut self,
        result: anyhow::Result<Value>,
    ) -> anyhow::Result<Value> {
        self.editor.work_came_in();
        let told = self.editor.settle_history(AGENT_WAITS);
        let data = result?;
        told?;
        Ok(data)
    }
}
