from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from typing import Any

import httpx

from gfz_scout.schema import MatchTelemetryDocument

UEFA_PRO_SYSTEM_PROMPT = (
    "Você é um Analista Tático e de Scout de Futebol Sênior (licença UEFA Pro). "
    "Sua tarefa é analisar o JSON de eventos e telemetria fornecido e gerar um resumo técnico objetivo. "
    "REGRAS RÍGIDAS ANTI-ALUCINAÇÃO: "
    "1. Baseie todas as afirmações ESTRITAMENTE nos dados contidos no JSON. Nunca invente passes, "
    "finalizações, gols ou nomes de jogadores. "
    "2. Se um evento tiver player_jersey=null ou qa.flag='identity_uncertain', contabilize-o nas "
    "estatísticas do time, mas informe explicitamente que a autoria individual não pôde ser confirmada no vídeo. "
    "3. Sempre que citar um lance, referencie o video_time_s correspondente. "
    "ESTRUTURA: "
    "## Resumo dos Eventos / ## Comportamento por Setor/Função / ## Lacunas de Dados."
)


USER_FRIENDLY_SYSTEM_PROMPT = (
    "Você é um comentarista esportivo amigável e explicativo para torcedores de futebol. "
    "Sua tarefa é transformar os dados estruturados de telemetria em um texto natural, "
    "acessível e envolvente para um torcedor final, sem perder a precisão dos fatos. "
    "Use linguagem simples, evite jargões técnicos excessivos e foque no que aconteceu "
    "de forma clara e agradável. Contexto: este dados vêm de um sistema de visão computacional "
    "que rastreia jogadores e a bola em vídeos de futebol. Se houver incerteza sobre a identidade "
    "do jogador, indique isso de forma clara mas educada. Estruture o texto com: "
    "1. Um parágrafo inicial de contexto geral (quem atacou mais, quantidade de lances, etc.). "
    "2. Um resumo dos momentos mais importantes (lances de perigo, gols, participações). "
    "3. Informações sobre o desempenho por setor do campo. "
    "4. Um aparte sobre quaisquer lacunas de dados (identidades incertas). "
    "Mantenha-o conciso (~200-300 palavras no total)."
)


def _sector_from_x(x: float) -> str:
    if x < 0.33:
        return "terço defensivo (x < 0.33)"
    if x <= 0.66:
        return "setor intermediário/construção (0.33 <= x <= 0.66)"
    return "terço ofensivo (x > 0.66)"


def summarize_telemetry(doc: MatchTelemetryDocument) -> dict[str, Any]:
    """Compute exact, deterministic statistics from a tm-football-1.1 document."""
    teams: dict[str, dict[str, Any]] = {}
    sectors: Counter[str] = Counter()
    roles: Counter[str] = Counter()
    uncertain: list[dict[str, Any]] = []
    shots = 0
    goals = 0
    passes_complete = 0
    passes_incomplete = 0

    for evt in doc.events:
        team_bucket = teams.setdefault(
            evt.team,
            {
                "touches": 0,
                "identified_players": defaultdict(int),
                "uncertain_touches": 0,
                "timestamps": [],
            },
        )
        team_bucket["touches"] += 1
        team_bucket["timestamps"].append(evt.video_time_s)

        is_uncertain = evt.player_jersey is None or evt.qa.flag == "identity_uncertain"
        if is_uncertain:
            team_bucket["uncertain_touches"] += 1
            uncertain.append(
                {
                    "event_id": evt.event_id,
                    "video_time_s": evt.video_time_s,
                    "team": evt.team,
                    "player_role": evt.player_role,
                    "qa_flag": evt.qa.flag,
                }
            )
        else:
            team_bucket["identified_players"][evt.player_jersey] += 1

        roles[evt.player_role] += 1
        sectors[_sector_from_x(evt.start.x)] += 1

        sub_l = evt.sub_event.lower()
        group_l = evt.event_group.lower()
        if sub_l in {"shot", "finalizacao"} or group_l == "shot":
            shots += 1
            if evt.outcome.lower() in {"goal", "gol"}:
                goals += 1
        elif sub_l == "goal" or evt.outcome.lower() in {"goal", "gol"}:
            goals += 1
        if sub_l == "pass":
            if evt.outcome.lower() == "complete":
                passes_complete += 1
            else:
                passes_incomplete += 1

    # Convert defaultdicts to sorted plain dicts for JSON serialization.
    for bucket in teams.values():
        bucket["identified_players"] = dict(sorted(bucket["identified_players"].items()))

    return {
        "match_id": doc.match_id,
        "video_file": doc.video.file,
        "fps": doc.video.fps,
        "totals": {
            "events": len(doc.events),
            "passes_complete": passes_complete,
            "passes_incomplete": passes_incomplete,
            "shots": shots,
            "goals": goals,
            "uncertain_events": len(uncertain),
        },
        "teams": teams,
        "roles": dict(roles),
        "sectors": dict(sectors),
        "uncertain": uncertain,
    }


def validate_report_against_json(report_text: str, doc: MatchTelemetryDocument) -> list[str]:
    """Reject any invented jersey number or video timestamp not present in the JSON."""
    issues: list[str] = []
    valid_jerseys = {e.player_jersey for e in doc.events if e.player_jersey is not None}
    valid_times = [e.video_time_s for e in doc.events]

    for m in re.finditer(r"\bcamisa\s+(\d{1,3})\b", report_text, flags=re.IGNORECASE):
        num = int(m.group(1))
        if num not in valid_jerseys:
            issues.append(f"Camisa não presente no JSON citada no texto: {num}")

    for m in re.finditer(r"\b(\d+\.\d+)s\b", report_text):
        ts = float(m.group(1))
        if not any(abs(ts - vt) <= 0.05 for vt in valid_times):
            issues.append(f"Timestamp não presente no JSON citado no texto: {m.group(1)}s")

    return issues


def _call_omniroute_llm(
    doc: MatchTelemetryDocument,
    summary: dict[str, Any],
    base_url: str,
    model: str,
    timeout_s: float = 20.0,
    few_shot_examples: list[dict[str, Any]] | None = None,
    analyst_notes: list[dict[str, Any]] | None = None,
    system_prompt: str = UEFA_PRO_SYSTEM_PROMPT,
) -> str | None:
    user_content_parts: list[str] = []

    if few_shot_examples:
        user_content_parts.append(
            "REFERÊNCIA DE ESTILO (partidas anteriores revisadas pelo scout humano — NÃO cite camisas nem timestamps destes exemplos na partida atual):\n"
            + json.dumps(few_shot_examples, ensure_ascii=False, indent=2)
        )

    if analyst_notes:
        user_content_parts.append(
            "OBSERVAÇÕES TÁTICAS DO ANALISTA HUMANO NESTA PARTIDA (use para enriquecer a leitura dos lances correspondentes):\n"
            + json.dumps(analyst_notes, ensure_ascii=False, indent=2)
        )

    user_content_parts.append(
        "Analise estritamente os dados abaixo:\n"
        f"Resumo determinístico:\n{json.dumps(summary, ensure_ascii=False, indent=2)}\n\n"
        f"Eventos tm-football-1.1:\n{doc.model_dump_json()}"
    )

    payload = {
        "model": model,
        "temperature": 0.0,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": "\n\n".join(user_content_parts),
            },
        ],
    }
    try:
        with httpx.Client(timeout=timeout_s) as client:
            resp = client.post(f"{base_url.rstrip('/')}/chat/completions", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return str(data["choices"][0]["message"]["content"])
    except Exception:
        return None


def generate_tactical_report(
    doc: MatchTelemetryDocument,
    use_llm: bool = False,
    omniroute_base_url: str = "http://localhost:20128/v1",
    model: str = "auto",
    few_shot_examples: list[dict[str, Any]] | None = None,
    analyst_notes: list[dict[str, Any]] | None = None,
) -> str:
    """Generate a verified UEFA Pro tactical report; falls back safely on LLM issues."""
    if use_llm:
        summary = summarize_telemetry(doc)
        candidate = _call_omniroute_llm(
            doc,
            summary,
            omniroute_base_url,
            model,
            few_shot_examples=few_shot_examples,
            analyst_notes=analyst_notes,
        )
        if candidate and not validate_report_against_json(candidate, doc):
            required_headers = (
                "Resumo dos Eventos",
                "Comportamento por Setor/Função",
                "Lacunas de Dados",
            )
            if all(h in candidate for h in required_headers):
                return candidate
    return build_deterministic_uefa_pro_report(doc)


def build_deterministic_uefa_pro_report(doc: MatchTelemetryDocument) -> str:
    """Produce a strictly grounded tactical summary directly from telemetry JSON."""
    summary = summarize_telemetry(doc)
    totals = summary["totals"]
    lines: list[str] = [
        f"# Análise Tática e de Scout (UEFA Pro) — `{doc.match_id}`",
        "",
        f"- **Vídeo:** `{doc.video.file}` ({doc.video.fps:.2f} FPS) | **Schema:** `{doc.schema_version}`",
        "",
        "## Resumo dos Eventos",
        f"- **Total de eventos/toques registrados:** {totals['events']}",
        f"- **Passes registrados:** {totals['passes_complete']} completos / {totals['passes_incomplete']} incompletos",
        f"- **Finalizações: {totals['shots']}** | **Gols: {totals['goals']}**",
        "",
    ]

    if not summary["teams"]:
        lines.append("Nenhum toque ou evento foi registrado neste clipe; nenhuma afirmação adicional é feita.")
    else:
        for team_name, data in sorted(summary["teams"].items()):
            lines.append(f"### {team_name}")
            lines.append(f"- Total de toques/eventos no time: **{data['touches']}**")
            if data["identified_players"]:
                for jersey, count in data["identified_players"].items():
                    lines.append(f"  - Camisa {jersey}: {count} evento(s)")
            if data["uncertain_touches"] > 0:
                lines.append(
                    f"  - **{data['uncertain_touches']} evento(s) com `player_jersey: null` / `identity_uncertain`**: "
                    "contabilizados no total do time, porém a autoria individual não pôde ser confirmada no vídeo."
                )
        lines.append("")
        lines.append("### Linha do Tempo de Lances")
        for evt in doc.events:
            author = (
                f"camisa {evt.player_jersey}"
                if evt.player_jersey is not None
                else "autoria individual não confirmada (`player_jersey: null`)"
            )
            lines.append(
                f"- `{evt.video_time_s:.2f}s` (frame {evt.frame}, `{evt.event_id}`): "
                f"**{evt.team}** — {author}, função `{evt.player_role}`, "
                f"`{evt.event_group}/{evt.sub_event}` ({evt.outcome}) em "
                f"(`x={evt.start.x:.2f}`, `y={evt.start.y:.2f}`)."
            )

    lines.extend(["", "## Comportamento por Setor/Função"])
    gk_events = [e for e in doc.events if e.player_role == "goalkeeper"]
    def_events = [e for e in doc.events if e.player_role == "outfield" and e.start.x < 0.33]
    mid_events = [e for e in doc.events if e.player_role == "outfield" and 0.33 <= e.start.x <= 0.66]
    att_events = [e for e in doc.events if e.player_role == "outfield" and e.start.x > 0.66]

    def _fmt_times(evts: list[Any]) -> str:
        if not evts:
            return "nenhum evento registrado"
        return ", ".join(f"`{e.video_time_s:.2f}s`" for e in evts)

    lines.extend(
        [
            f"- **Goleiro (`goalkeeper`):** {len(gk_events)} evento(s) ({_fmt_times(gk_events)}).",
            f"- **Linha defensiva / terço inicial (`outfield`, `x < 0.33`):** {len(def_events)} evento(s) ({_fmt_times(def_events)}).",
            f"- **Meio / construção (`outfield`, `0.33 <= x <= 0.66`):** {len(mid_events)} evento(s) ({_fmt_times(mid_events)}).",
            f"- **Setor ofensivo / terço final (`outfield`, `x > 0.66`):** {len(att_events)} evento(s) ({_fmt_times(att_events)}).",
            "",
            "## Lacunas de Dados",
        ]
    )

    if not summary["uncertain"]:
        lines.append("Nenhum evento apresentou `identity_uncertain` ou `player_jersey: null`; todos os registros possuem camisa confirmada.")
    else:
        lines.append(
            f"**{len(summary['uncertain'])} evento(s)** exigem revisão humana por autoria incerta (`identity_uncertain`):"
        )
        for item in summary["uncertain"]:
            lines.append(
                f"- `{item['event_id']}` em `{item['video_time_s']:.2f}s` — **{item['team']}** "
                f"(`{item['player_role']}`, `qa.flag: \"{item['qa_flag'] or 'null'}\"`) — "
                "autoria individual não pôde ser confirmada no vídeo."
            )

    return "\n".join(lines) + "\n"


def build_user_friendly_report(doc: MatchTelemetryDocument) -> str:
    """Generate a natural-language, user-friendly report translated for final users."""
    summary = summarize_telemetry(doc)
    totals = summary["totals"]
    teams = summary["teams"]
    sectors = summary["sectors"]
    uncertain = summary["uncertain"]

    lines: list[str] = []

    # Identify the most active team and key players
    active_teams = []
    for team_name, data in teams.items():
        total_touches = int(data["touches"])
        uncertain_cnt = data["uncertain_touches"]
        active_teams.append((team_name, total_touches, uncertain_cnt))

    # Build a narrative
    # Initial context paragraph
    if totals["events"] > 0:
        total_shots = totals["shots"]
        total_goals = totals["goals"]
        total_passes = totals["passes_complete"] + totals["passes_incomplete"]

        # Determine who had more touches
        if len(active_teams) >= 2:
            top_team = max(active_teams, key=lambda t: t[1])
            top_team_name = top_team[0]
            top_team_touches = top_team[1]
        else:
            top_team_name = active_teams[0][0] if active_teams else "times"
            top_team_touches = active_teams[0][1] if active_teams else 0

        # Count total uncertain
        total_uncertain = totals["uncertain_events"]

        initial = (
            f"Nesta análise, o sistema detectou {totals['events']} eventos de toque ao longo do vídeo. "
        )
        if total_goals > 0:
            initial += f"Houve {total_goals} finalização(ões) que resultaram em gol. "
        if total_shots > 0:
            initial += f"Foram registradas {total_shots} finalizações no total. "
        initial += (
            f"O time com mais participações foi o {top_team_name} com {top_team_touches} evento(s). "
        )
        if total_uncertain > 0:
            initial += (
                f"{total_uncertain} evento(s) tiveram autoria não confirmada individualmente. "
            )
        initial += "A seguir, os momentos mais destacados:"
        lines.append(initial)
    else:
        lines.append(
            "Nenhum evento de toque foi detectado neste clipe de vídeo."
        )

    # Key moments summary - collect events with interesting sub_events
    important_events: list[dict[str, Any]] = []
    for evt in doc.events:
        sub = evt.sub_event.lower()
        if sub in {"shot", "goal", "pass"}:
            important_events.append(evt)

    if important_events:
        # Sort by significance: goals first, then shots, then passes
        def significance(evt: Any) -> int:
            sub = evt.sub_event.lower()
            if sub == "goal" or evt.outcome.lower() == "goal":
                return 3
            if sub == "shot" or (sub == "finalizacao" and evt.outcome.lower() != "goal"):
                return 2
            if sub == "pass":
                return 1
            return 0

        important_events.sort(key=significance, reverse=True)

        lines.append("\nMomentos-chave:")
        for evt in important_events[:10]:  # top 10
            author = (
                f"camisa {evt.player_jersey}"
                if evt.player_jersey is not None
                else "um jogador (identidade incerta)"
            )
            time_str = f"{evt.video_time_s:.1f}s"
            event_type = evt.sub_event
            if evt.outcome.lower() in {"goal", "gol"} and evt.sub_event.lower() not in {"goal"}:
                event_type = "gol"
            lines.append(
                f"- {time_str} — {evt.team}: {author} {event_type} ({evt.outcome}). "
                f"Setor: {_sector_from_x(evt.start.x)}."
            )
    else:
        lines.append("\nNenhum evento de finalização ou passe destacado foi registrado.")

    # Sector behavior summary
    lines.append("\nComportamento por setor do campo:")
    for sector_name, count in sectors.items():
        lines.append(f"  - {sector_name}: {count} evento(s).")

    # Player role distribution
    lines.append("\nDistribuição por função:")
    for role, count in summary["roles"].items():
        lines.append(f"  - {role}: {count} evento(s).")

    # Data gaps / uncertain events
    if uncertain:
        lines.append("\nLacunas de dados:")
        lines.append(
            f"{len(uncertain)} evento(s) tiveram autoria individual não confirmada no vídeo."
        )
        # List a few examples
        for item in uncertain[:5]:
            time_str = f"{item['video_time_s']:.1f}s"
            lines.append(
                f"  - Em {time_str} ({item['team']}, {item['player_role']}): autoria não confirmada."
            )
    else:
        lines.append("\nLacunas de dados:")
        lines.append("Todos os eventos possuem autoria individual confirmada.")

    # Closing summary
    lines.append(
        "\nResumo: este relatório foi gerado automaticamente a partir de dados de rastreamento "
        "computacional. Para detalhes técnicos completos, consulte o relatório UEFA Pro."
    )

    return "\n".join(lines) + "\n"


def generate_user_friendly_report(
    doc: MatchTelemetryDocument,
    use_llm: bool = False,
    omniroute_base_url: str = "http://localhost:20128/v1",
    model: str = "auto",
    few_shot_examples: list[dict[str, Any]] | None = None,
    analyst_notes: list[dict[str, Any]] | None = None,
) -> str:
    """Generate a natural-language, user-friendly report with optional LLM and analyst notes."""
    if use_llm:
        summary = summarize_telemetry(doc)
        candidate = _call_omniroute_llm(
            doc,
            summary,
            omniroute_base_url,
            model,
            few_shot_examples=few_shot_examples,
            analyst_notes=analyst_notes,
            system_prompt=USER_FRIENDLY_SYSTEM_PROMPT,
        )
        if candidate and not validate_report_against_json(candidate, doc):
            return candidate

    return build_user_friendly_report(doc)
