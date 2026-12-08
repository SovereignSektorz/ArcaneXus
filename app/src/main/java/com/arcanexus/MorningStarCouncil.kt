package com.arcanexus

/**
 * Local deterministic policy gate.
 *
 * This is a policy scaffold, not six autonomous AI agents. No model calls,
 * hardware actions, or external side effects occur here. Unknown capabilities
 * remain denied until separately implemented and explicitly authorized.
 */
object MorningStarCouncil {
    data class Vote(val core: String, val decision: String, val reason: String)

    data class Assessment(
        val allowed: Boolean,
        val votes: List<Vote>,
        val summary: String
    )

    private val coreNames = listOf(
        "Executive",
        "Explorer",
        "Validator",
        "Economist",
        "Orchestrator",
        "Chronicle"
    )

    fun assessHardwareEvent(keyCode: Int, explicitlyAuthorized: Boolean = false): Assessment {
        val votes = coreNames.map { core ->
            when (core) {
                "Executive" -> Vote(
                    core,
                    if (explicitlyAuthorized) "REVIEW" else "DENY",
                    if (explicitlyAuthorized) "Explicit authorization requires validation" else "No explicit user authorization"
                )
                "Explorer" -> Vote(core, "ABSTAIN", "No registered capability mapping")
                "Validator" -> Vote(core, "DENY", "Hardware action mapping and safety checks are absent")
                "Economist" -> Vote(core, "ABSTAIN", "No bounded cost or resource policy supplied")
                "Orchestrator" -> Vote(core, "DENY", "No execution plan is registered")
                else -> Vote(core, "ALLOW_AUDIT_ONLY", "Record the event; do not execute")
            }
        }

        // Fail closed: only unanimous ALLOW can ever authorize an action.
        // This scaffold intentionally has no ALLOW-producing path.
        val allowed = votes.all { it.decision == "ALLOW" }
        return Assessment(
            allowed = allowed,
            votes = votes,
            summary = if (allowed) "AUTHORIZED" else "DENIED_NO_EXECUTION"
        )
    }
}
