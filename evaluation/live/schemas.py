"""Local wire-shape audit; actual server compatibility remains unverified until authorized smoke."""
import json
from marketing_team.models import Analysis,ResearchPlan,ResearchReport,AgentResult,StrategyReport,ReviewReport,CreativeReport
from marketing_team.providers import strict_schema
from marketing_team.supervisor import CoordinatorDecisionV2
from evaluation.system.models import SingleDecision,SystemAnswer
from .security import digest


def inventory():
    result={}
    for model in (Analysis,CoordinatorDecisionV2,ResearchPlan,ResearchReport,StrategyReport,ReviewReport,CreativeReport,AgentResult,SingleDecision,SystemAnswer):
        schema=strict_schema(model);objects=nullable=enums=0;keywords=set();max_depth=0
        def visit(node,depth=0,seen=frozenset()):
            nonlocal objects,nullable,enums,max_depth
            if isinstance(node,dict):
                max_depth=max(max_depth,depth)
                if node.get('type')=='object' and 'properties' in node:
                    objects+=1
                    assert node.get('additionalProperties') is False
                    assert set(node.get('required',[]))==set(node['properties'])
                if node.get('type')=='null':nullable+=1
                if 'enum' in node:enums+=1
                keywords.update(k for k in node if k in ('minLength','maxLength','minimum','maximum','minItems','maxItems','anyOf'))
                ref=node.get('$ref')
                if ref and ref not in seen and ref.startswith('#/$defs/'):
                    visit(schema['$defs'][ref.split('/')[-1]],depth+1,seen|{ref})
                for key,child in node.items():
                    if key!='$defs':visit(child,depth+1,seen)
            elif isinstance(node,list):
                for child in node:visit(child,depth+1,seen)
        visit(schema)
        result[model.__name__]={'wire_sha256':digest(schema),'objects_visited':objects,'nullable_branches':nullable,
             'wire_utf8_bytes':len(json.dumps(schema,ensure_ascii=False).encode()),
             'enum_nodes':enums,'maximum_structural_depth':max_depth,'constraint_keywords':sorted(keywords),
             'live_compatibility':'UNVERIFIED','schema':schema}
    return result
