//! `strehl serves`: what this program can be asked, as JSON.
//!
//! The bench (`scripts/bench`) may be newer than the program that it finds. A
//! switch is a name in the environment, and an older program passes over a name
//! that it does not know without a word. So the bench asks here first. All of
//! it is read from the program itself: the commands and their options from the
//! parser, the switches from the register compiled into it.

use crate::switches::{Form, Stage, register};
use serde_json::{Map, Value, json};

/// The form of this answer. A new key does not raise it; a changed one does.
const SERVES: u32 = 1;

/// The long options of a command, and its own commands below it.
fn options(command: &clap::Command) -> Value {
    let mut long: Vec<&str> = command
        .get_arguments()
        .filter_map(|a| a.get_long())
        .collect();
    long.sort_unstable();
    let below: Map<String, Value> = command
        .get_subcommands()
        .map(|c| (c.get_name().to_string(), options(c)))
        .collect();
    let mut said = json!({ "options": long });
    if !below.is_empty() {
        said["commands"] = Value::Object(below);
    }
    said
}

fn form(form: Form) -> &'static str {
    match form {
        Form::Words => "words",
        Form::Number(..) => "number",
        Form::Int(..) => "int",
        Form::Numbers(..) => "numbers",
        Form::Path => "path",
        Form::Text => "text",
    }
}

/// What the program serves. `command` is its whole command line.
pub fn answer(command: &clap::Command) -> Value {
    let commands: Map<String, Value> = command
        .get_subcommands()
        .map(|c| (c.get_name().to_string(), options(c)))
        .collect();
    let switches: Map<String, Value> = register()
        .switches
        .iter()
        .map(|s| {
            let stage = match s.stage {
                Stage::Before => "before",
                Stage::Merge => "merge",
                Stage::After => "after",
                Stage::Machine => "machine",
            };
            let said = json!({ "stage": stage, "form": form(s.form), "values": s.values });
            (s.name.clone(), said)
        })
        .collect();
    json!({
        "serves": SERVES,
        "program": "strehl",
        "version": env!("CARGO_PKG_VERSION"),
        "build": env!("STREHL_BUILD_ID"),
        "commit": env!("STREHL_BUILD_COMMIT"),
        "window_form": crate::merge_cmd::window::FORM,
        "commands": commands,
        "switches": switches,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use clap::CommandFactory;

    fn said() -> Value {
        answer(&crate::Cli::command())
    }

    fn has(said: &Value, command: &str, option: &str) -> bool {
        said["commands"][command]["options"]
            .as_array()
            .is_some_and(|all| all.iter().any(|o| o == option))
    }

    #[test]
    fn it_names_the_commands_that_the_help_hides_too() {
        let said = said();
        assert!(has(&said, "window", "finish"));
        assert!(has(&said, "stack", "keep-window"));
        assert!(has(&said, "shots", "at"), "a hidden command is served too");
        assert!(!has(&said, "stack", "no-such-option"));
        assert!(said["commands"]["no-such-command"].is_null());
    }

    #[test]
    fn it_names_every_switch_of_the_register() {
        let said = said();
        let named = said["switches"].as_object().unwrap();
        assert_eq!(named.len(), register().switches.len());
        let rule = &named["STREHL_PYRAMID_COARSE_EVIDENCE"];
        assert!(
            rule["values"]
                .as_array()
                .unwrap()
                .iter()
                .any(|v| v == "relative-contrast")
        );
        assert!(!named.contains_key("STREHL_NO_SUCH_SWITCH"));
    }

    #[test]
    fn it_says_which_program_it_is() {
        let said = said();
        assert_eq!(said["build"], env!("STREHL_BUILD_ID"));
        assert!(!said["commit"].as_str().unwrap().is_empty());
        assert_eq!(said["window_form"], crate::merge_cmd::window::FORM);
    }
}
