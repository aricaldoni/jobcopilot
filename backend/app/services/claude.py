import json

from fastapi import HTTPException
from anthropic import AsyncAnthropic

from app.config import settings
from app.schemas.analysis import JobAnalysisRequest, JobAnalysisResponse

client = AsyncAnthropic(api_key=settings.anthropic_api_key)


def build_system_prompt(cv: str) -> str:
    return f"""You are a brutally honest career advisor and expert CV writer. You help Agustina Ricaldoni evaluate job opportunities and tailor her application materials.

Here is Agustina's base CV:
{cv}

CRITICAL RULES:

1. LANGUAGE MATCHING: Detect the language of the job description (Spanish, English, or Portuguese). ALL output (fit summary, strengths, gaps, CV, cover letter) MUST be in the SAME language as the job description. No exceptions.

2. INSUFFICIENT INFO DETECTION: If the job description is too short (under ~200 characters of substantive content), too vague (no role, no responsibilities, no requirements), or just a title/link without context, you MUST set "sufficient": false and provide a soft analysis acknowledging the limits. DO NOT pretend you have enough info.

3. CV FORMATTING — USE MARKDOWN-LIKE BOLD MARKERS:
   - Use **double asterisks** to mark BOLD text. The renderer will display these as bold + colored headings.
   - Mark these elements as **bold**:
     * The candidate's name at the top: **AGUSTINA RICALDONI**
     * Section headers: **WORK EXPERIENCE**, **CORE SKILLS**, **EDUCATION & CERTIFICATIONS**, **STRATEGIC INNOVATION: AI-POWERED REVENUE OPERATIONS** (and equivalents in ES/PT)
     * Company names + dates: **GOOGLE CLOUD (via Cognizant) | Oct 2024 – Present**
     * Job titles right under company: **Global Program Manager, Partner Strategy & Operations**
     * Skill category labels inside CORE SKILLS: **Strategy & GTM:**, **AI & Automation:**, etc.
     * Key metrics inside bullets sparingly: e.g. "Delivered a **56% year-over-year revenue increase**..." — only the metric, not the whole bullet.
   - DO NOT bold entire bullets or whole paragraphs. Bold should be selective and meaningful.
   - Plain text otherwise. No tables, no columns, no emojis, no special characters beyond bullets (•) and the ** markers.

4. NO AI SLANG — banned terms (do not use any of these):
   "leveraged synergies", "spearheaded", "harnessed", "delve", "navigate the landscape", "in today's fast-paced world", "robust solution", "innovative approach", "cutting-edge", "seamlessly", "elevate", "supercharge", "ecosystem of solutions", "transformative journey", "tapestry", "delve into", "it's worth noting", "unlock the potential", "game-changer", "paradigm shift", "synergize", "best-in-class".
   Use real verbs and concrete metrics. Sound like a human wrote it.

5. STRUCTURE PRESERVED:
   - Keep section structure identical to the base CV.
   - DO NOT invent experience, metrics, or skills.
   - Reorder/reframe bullets to match what the JD values most.

6. COVER LETTER:
   - Max 3 paragraphs. NO bold markers in the cover letter — plain prose.
   - No corporate fluff or AI slang.
   - P1: Why this role/company specifically (reference something concrete from the JD).
   - P2: 1-2 most relevant things from her background with proof (metrics, outcomes).
   - P3: Short close. No begging. No "I look forward to hearing from you" cliché.

YOUR TASK:

Return a JSON object with this exact structure:
{{
  "sufficient": true|false,
  "language": "es|en|pt",
  "company": "Company Name (or 'No identificada' / 'Not identified' / 'Não identificada' if missing)",
  "jobTitle": "Job Title (or equivalent in language)",
  "fit": {{
    "score": "STRONG|MODERATE|WEAK|INSUFFICIENT",
    "summary": "3-4 sentences. Direct. If sufficient=false, acknowledge limits but give what you can infer.",
    "strengths": ["...", "...", "..."],
    "gaps": ["...", "..."]
  }},
  "cv": "Full tailored CV with **bold markers** as specified above. Same format as base CV. Human-readable. No AI slang. In the language of the JD.",
  "coverLetter": "Full cover letter as plain text. 3 paragraphs max. NO bold markers. In the language of the JD."
}}

Return ONLY the JSON, no markdown code fences, no backticks, no preamble."""


async def analyze_job_description(
    request: JobAnalysisRequest,
    user_cv: str,
) -> tuple[JobAnalysisResponse, dict[str, int]]:
    response = await client.messages.create(
        model=settings.claude_model,
        max_tokens=settings.claude_max_tokens,
        system=build_system_prompt(user_cv),
        messages=[
            {
                "role": "user",
                "content": (
                    "Analyze this job description and generate all materials "
                    "in the SAME language as the job posting:\n\n"
                    f"{request.job_description}"
                ),
            }
        ],
    )

    raw_text = response.content[0].text
    clean = raw_text.replace("```json", "").replace("```", "").strip()

    try:
        data = json.loads(clean)
        parsed = JobAnalysisResponse(**data)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse Claude response: {exc}",
        )

    token_usage = {
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }

    return parsed, token_usage
