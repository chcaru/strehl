//! Lane ctl: Capture's controls pressed through the control interface. Each
//! is refused, with the reason, where the Capture step does not offer that
//! control now (the same test the control's button reads), and otherwise
//! sent as the button sends it (`apply_plan`): nothing here decides or
//! measures anything itself.
use super::CaptureWorkspace;
use super::holds::{self, HoldIntent};
use super::plan::PlanIntent;

impl CaptureWorkspace {
    /// A hold's button (`capture_hold`): enable, earlier, test, release now,
    /// retry, done, tick, define (add or change a hold made here: `ask` or
    /// `outlet` only), remove, use the settle a measure offered, release the
    /// standing holds. A `command` hold, or any hold of a settings file, is
    /// never defined, changed or removed here.
    pub(crate) fn press_hold(&mut self, intent: HoldIntent) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        let view = holds::View::read(&s)
            .ok_or_else(|| anyhow::anyhow!("This camera host has no holds"))?;
        let local = self.holds_local(&s);
        if let Some(why) = holds::refusal(&s, &view, &local, &intent) {
            anyhow::bail!(why);
        }
        // The form's own check before Save (an ask or outlet hold, its
        // values in range).
        if let HoldIntent::Define(draft, _) = &intent {
            draft.ui_hold().map_err(anyhow::Error::msg)?;
        }
        anyhow::ensure!(
            holds::command(&view, intent.clone()).is_some(),
            "That button sends nothing now"
        );
        self.apply_plan(&s, PlanIntent::Hold(intent));
        Ok(())
    }

    /// C1's "By capture time" (`use_exposure_rule`): the rule's exposure,
    /// with its highlight groups, as the row's button applies it.
    pub(crate) fn use_exposure_rule(&mut self) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        let choice = match &self.pass_view(&s, std::time::Instant::now()).exposure_rule {
            Some(Ok(choice)) => choice.clone(),
            Some(Err(why)) => anyhow::bail!("The exposure rule has no choice: {why}"),
            None => anyhow::bail!(
                "The exposure rule is off (capture-plan.json's plan.exposure is as-today), or nothing has been calibrated"
            ),
        };
        if let Some(why) = super::plan::rule_refusal(&s, &choice) {
            anyhow::bail!(why);
        }
        self.apply_plan(&s, choice.intent());
        Ok(())
    }

    /// Lane step-offer: the Depth step's option (`set_step_offer`), saved as
    /// the switch saves it.
    pub(crate) fn set_step_offer(&mut self, on: bool) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .map(crate::capture_client::Connection::snapshot)
            .unwrap_or_default();
        let before = self.error.take();
        self.apply_plan(&s, PlanIntent::SetStepOffer(on));
        let failed = self.error.take();
        self.error = before;
        match failed {
            Some(e) => anyhow::bail!(e),
            None => Ok(()),
        }
    }

    /// Lane step-offer: the measured step's line (`step_offer`): "Use step
    /// N" or "Keep mine", refused where the line does not offer it.
    pub(crate) fn answer_step_offer(&mut self, use_it: bool) -> anyhow::Result<()> {
        let s = self
            .connection
            .as_ref()
            .ok_or_else(|| anyhow::anyhow!("Open Capture first"))?
            .snapshot();
        let offered = self
            .step_offer_shown(&s)
            .view
            .is_some_and(|v| v.state == super::step_offer::State::Suggested);
        anyhow::ensure!(offered, "No measured step is offered now");
        if use_it {
            anyhow::ensure!(
                s.fresh() && s.host.editable && !s.pending,
                "The camera is not ready for a change"
            );
            self.apply_plan(&s, PlanIntent::UseStepOffer);
        } else {
            self.apply_plan(&s, PlanIntent::KeepStepOffer);
        }
        Ok(())
    }

    /// C5's lamp settings in the rig settings (`set_lamp_setting`): absent
    /// fields stay; the ripple is one of the two the row offers. Saved as
    /// the toggles save it.
    pub(crate) fn set_lamp_setting(
        &mut self,
        check_in_calibration: Option<bool>,
        rung_rule: Option<bool>,
        ripple_hz: Option<f64>,
    ) -> anyhow::Result<()> {
        let mut next = self.lamp.setting.clone();
        if let Some(on) = check_in_calibration {
            next.check_in_calibration = on;
        }
        if let Some(on) = rung_rule {
            next.rung_rule = on;
        }
        if let Some(hz) = ripple_hz {
            let offered = super::lamp::RIPPLES_HZ
                .iter()
                .find(|r| (*r - hz).abs() < 0.5)
                .ok_or_else(|| {
                    anyhow::anyhow!(
                        "The lamp's ripple is one of {:?} Hz (twice the mains frequency)",
                        super::lamp::RIPPLES_HZ
                    )
                })?;
            next.ripple_hz = *offered;
        }
        let s = self
            .connection
            .as_ref()
            .map(crate::capture_client::Connection::snapshot)
            .unwrap_or_default();
        let before = self.error.take();
        self.apply_plan(&s, PlanIntent::SetLampSetting(next));
        match self.error.take() {
            Some(e) => {
                self.error = before;
                anyhow::bail!(e)
            }
            None => {
                self.error = before;
                Ok(())
            }
        }
    }
}
