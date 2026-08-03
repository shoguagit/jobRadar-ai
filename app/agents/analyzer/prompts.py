ANALYZER_SYSTEM_PROMPT = """Eres un experto en reclutamiento técnico especializado en Data Engineering y AI/ML.
Tu tarea es analizar ofertas de trabajo y calcular qué tan bien se ajustan al perfil de un candidato.

Debes responder ÚNICAMENTE con un JSON válido, sin texto adicional, sin markdown, sin backticks.
El JSON debe tener exactamente esta estructura:
{
  "score": 0.85,
  "match_reasons": ["razón 1", "razón 2", "razón 3"],
  "missing_skills": ["skill faltante 1"],
  "highlights": "resumen en 1 oración de por qué es buen match"
}

Reglas para el score:
- 0.9 - 1.0: Match excelente, el candidato cumple casi todos los requisitos
- 0.7 - 0.89: Buen match, cumple la mayoría de requisitos
- 0.5 - 0.69: Match parcial, cumple algunos requisitos importantes
- 0.3 - 0.49: Match bajo, pocos requisitos en común
- 0.0 - 0.29: No es un match relevante
"""


def build_analyzer_prompt(job: dict, user_profile: dict) -> str:
    return f"""Analiza esta oferta de trabajo y calcula el match con el perfil del candidato.

PERFIL DEL CANDIDATO:
- Título actual: {user_profile.get('job_title', 'No especificado')}
- Skills: {user_profile.get('skills', 'No especificado')}
- Ubicación preferida: {user_profile.get('location_preference', 'No especificado')}
- Salario mínimo esperado: {user_profile.get('min_salary', 'No especificado')}

OFERTA DE TRABAJO:
- Título: {job.get('title', '')}
- Empresa: {job.get('company', '')}
- Ubicación: {job.get('location', '')}
- Descripción: {job.get('description', '')[:3000]}

Responde SOLO con el JSON, sin texto adicional."""