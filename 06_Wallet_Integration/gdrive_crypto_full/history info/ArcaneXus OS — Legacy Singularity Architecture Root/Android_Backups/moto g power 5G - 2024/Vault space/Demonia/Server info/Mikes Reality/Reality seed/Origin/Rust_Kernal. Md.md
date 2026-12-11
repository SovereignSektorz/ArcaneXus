if coh < 0.4 {
    return None;
}if coh < 0.4 {
    return None;
}




economic: economic.clamp(0.0, 1.0),
operational: operational.clamp(0.0, 1.0),
continuity: coh,

self.axioms.retain(|a| !a.key.starts_with("fold_"))

let probe = (folded.economic + folded.operational + folded.continuity) / 3.0;

self.axioms.retain(|a| !a.key.starts_with("fold_"));
return None;
pub fn activate_fold(root: &Arc<Mutex<SovereignRoot>>) -> Option<FoldedGovernorState> {
    let mut r = root.lock().unwrap();
    r.fold_bind()
}