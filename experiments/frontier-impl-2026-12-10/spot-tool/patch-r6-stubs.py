"""Round 6: stubs with today's behaviour, so the failing tests compile on the previous head's code."""


def patch(p, pairs):
    s = open(p, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, a)
        s = s.replace(a, b)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


patch('crates/strehl-ui/src/jobs.rs', [
('''pub(crate) fn render_command(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
) -> Result<Command> {''', '''/// When the engine gets the run's recipe as `--region-recipe`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum RegionRecipeSending {
    Repairs,
    Always,
}

impl RegionRecipeSending {
    pub(crate) fn from_env_value(value: Option<&str>) -> Self {
        let _ = value;
        Self::Always
    }
}

pub(crate) fn render_command_with(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
    sending: RegionRecipeSending,
) -> Result<Command> {
    let _ = sending;
    render_command(request, source, partial)
}

pub(crate) fn render_command(
    request: &RenderRequest,
    source: &Path,
    partial: &Path,
) -> Result<Command> {'''),
])
patch('crates/strehl-ui/src/edit-workspace.rs', [
('''    /// A save succeeded: the line a refused or failed save left goes.''',
 '''    pub(crate) fn held_spot_count(&self) -> Option<usize> {
        None
    }

    pub(crate) fn discard_held_spots(&mut self) -> anyhow::Result<PathBuf> {
        anyhow::bail!("not built")
    }

    /// A save succeeded: the line a refused or failed save left goes.'''),
])
print('ok')
