"""Small, stable host-facing envelopes; versioned backend validators remain strict."""
from hashlib import sha256
from .engine import canonical

DISCOVERY_VERSION='transport-envelope-1'
CONFIGURATION={
    'type':'object',
    'description':('Versioned experiment configuration. Schema 3 / training-1 supports Upgrade 3.4 specialty policies, '
        'parameters.damage_identity and build_generation version 3. Nested experiment data is validated strictly '
        'by the adapter before queueing. See the versioned schema/examples; unsupported fields still reject.'),
    'properties':{
        'schema_version':{'type':'integer','minimum':1,'description':'Versioned backend schema: currently 1, 2 or 3.'},
        'ruleset':{'type':'string','minLength':1,'maxLength':100},
        'parameters':{'type':'object','additionalProperties':True,
            'description':'Explicit experimental parameters, including damage_identity; strict versioned backend validation.'},
        'matchups':{'type':'array','minItems':1,'maxItems':16,
            'items':{'type':'object','additionalProperties':True}},
        'build_generation':{'type':'object','properties':{
            'version':{'type':'integer','minimum':1,'description':'Generator version; 3 enables specialty/complementary policies.'}},
            'required':['version'],'additionalProperties':True},
        'trace_trials':{'type':'integer','minimum':0,'maximum':2}},
    'required':['schema_version'],
    # Other versioned shapes (e.g. spatial entities/events) are owned by their
    # backend schema, not copied thousands of times into the discovery catalog.
    'additionalProperties':True}


def diagnostics(tools,adapter_version):
    submission=tools['submit_experiment']['inputSchema']
    catalog=dict(tools=list(tools.values()))
    return dict(adapter_version=adapter_version,discovery_version=DISCOVERY_VERSION,
        submission_schema_sha256=sha256(canonical(submission).encode()).hexdigest(),
        tools_list_sha256=sha256(canonical(catalog).encode()).hexdigest(),
        submission_schema_bytes=len(canonical(submission).encode()),
        tools_list_bytes=len(canonical(catalog).encode()),
        supports_specialty_weapons=True,supported_training_generator_versions=[1,2,3],
        nested_validation='Strict versioned adapter validation before queue insertion; discovery envelope is intentionally extensible')
