# On-Call Runbook

## Rotation

The on-call rotation changes weekly, with handoff on Mondays at 10:00 UTC. Alerts are sent through PagerDuty.

## Response times

Acknowledge every page within 5 minutes. For a Sev1 incident the first response is expected within 15 minutes.

## Severity levels

| Severity | Meaning | First response |
|---|---|---|
| Sev1 | Full outage or data loss | 15 minutes |
| Sev2 | Major feature degraded for many customers | 1 hour |
| Sev3 | Minor issue with a workaround | Next business day |

## Escalation

If a Sev1 incident is not resolved after 30 minutes, escalate to the engineering manager on duty.

## Communication

During a Sev1 incident the status page must be updated every 30 minutes. The incident commander writes the customer message and Support sends it.

## Postmortems

A written postmortem is due within 5 business days for every Sev1 and Sev2 incident. Postmortems are blameless.

## On-call pay

Engineers receive $350 for each week on call and $50 for every page handled outside working hours.

## Handoff checklist

At handoff the outgoing engineer lists open incidents, silenced alerts and planned maintenance in the on-call channel.

