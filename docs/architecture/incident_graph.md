# Incident Graph

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	validate_incident(validate_incident)
	initialize_context(initialize_context)
	triage_subgraph(triage_subgraph)
	gather_evidence(gather_evidence)
	retrieve_runbooks(retrieve_runbooks)
	evidence_join(evidence_join)
	generate_hypotheses(generate_hypotheses)
	gather_additional_evidence(gather_additional_evidence)
	produce_diagnosis(produce_diagnosis)
	create_remediation_plan(create_remediation_plan)
	policy_and_risk_review(policy_and_risk_review)
	human_approval(human_approval)
	validate_edited_plan(validate_edited_plan)
	handle_rejection(handle_rejection)
	execute_read_only_steps(execute_read_only_steps)
	execute_remediation(execute_remediation)
	verify_outcome(verify_outcome)
	escalate(escalate)
	final_report(final_report)
	__end__([<p>__end__</p>]):::last
	__start__ --> validate_incident;
	create_remediation_plan --> policy_and_risk_review;
	escalate --> final_report;
	evidence_join --> generate_hypotheses;
	execute_read_only_steps --> verify_outcome;
	execute_remediation --> verify_outcome;
	gather_additional_evidence --> generate_hypotheses;
	gather_evidence --> retrieve_runbooks;
	generate_hypotheses -.-> escalate;
	generate_hypotheses -.-> gather_additional_evidence;
	generate_hypotheses -.-> produce_diagnosis;
	handle_rejection --> final_report;
	human_approval -.-> execute_remediation;
	human_approval -.-> handle_rejection;
	human_approval -.-> validate_edited_plan;
	initialize_context --> triage_subgraph;
	policy_and_risk_review -.-> escalate;
	policy_and_risk_review -.-> execute_read_only_steps;
	policy_and_risk_review -.-> human_approval;
	produce_diagnosis --> create_remediation_plan;
	retrieve_runbooks --> evidence_join;
	triage_subgraph --> gather_evidence;
	validate_edited_plan --> policy_and_risk_review;
	validate_incident --> initialize_context;
	verify_outcome -.-> escalate;
	verify_outcome -.-> final_report;
	verify_outcome -.-> gather_additional_evidence;
	final_report --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
