# Contexto de Nicho & Arquitetura de Domínio — GFZ (`gfzz`)

> **Arquivo de Contexto Obrigatório:** Fonte única de verdade sobre o posicionamento de negócio, rotina real de analistas e comentaristas no Brasil, conformidade fiscal/LGPD, arquitetura de baixo custo computacional e diretrizes técnicas para desenvolvedores e IAs.

---

## 1. Visão Geral & Rotina Operacional do Nicho

### 1.1 O Nicho e o Perfil do Negócio
- **Segmento / CNAEs sugeridos (validar com contabilidade):** `6203-1/00` (Desenvolvimento e licenciamento de programas de computador não-customizáveis — SaaS) e/ou `6319-4/00` (Portais, provedores de conteúdo e outros serviços de informação na internet).
- **Porte do Cliente Típico:** Clubes pequenos e de divisões inferiores (Série C, D, Estaduais A2/A3/B, categorias de base e futebol feminino), analistas de desempenho independentes, scouts autônomos e comentaristas/canais de futebol no YouTube.
- **Tese Central do GFZ (Abreviatura dos 3 sócios/amigos):** Ganhar mercado frente a plataformas proibitivas (Wyscout/Hudl) através de **baixo custo computacional** que viabiliza mensalidade acessível na web (jogos gravados primeiro; transmissões ao vivo na fase seguinte), com análise tática objetiva gerada por IA/LLM sem alucinação.
- **Jornada Diária / Rotina Real do Operador:**
  - *Antes do jogo / coleta:* baixa ou grava transmissões abertas (ex: YouTube de federações, Série C/D, base) via OBS ou `yt-dlp`, frequentemente trabalhando sozinho em notebook doméstico.
  - *Gargalo atual:* 4 a 6 horas marcando manualmente cada passe, posse e finalização no LongoMatch/planilha para montar cortes de vestiário, relatório do adversário ou pauta de comentário.
  - *Entrega:* precisa de números verificáveis com `timestamp` exato para revisar apenas lances duvidosos (ex: camisa ilegível) e gerar resumo tático pronto.

### 1.2 Glossário Terminológico do Setor
| Termo / Jargão | Significado Prático | Nome Recomendado no Código |
| :--- | :--- | :--- |
| **Clipe / Corte** | Trecho `.mp4` curto de melhores momentos ou lance específico | `video.file` / `match_id` |
| **Toque / Posse** | Contato sustentado entre pé do jogador e bola por `N` frames | `event_group="possession"` / `sub_event="touch" \| "pass"` |
| **Setor / Função** | Papel do atleta em campo (goleiro vs jogador de linha) e faixa de campo | `player_role` (`"goalkeeper" \| "outfield"`), `start.{x, y}` |
| **Identidade Incerta** | Quando o número da camisa está ilegível ou com baixa confiança OCR | `player_jersey: null`, `qa.flag="identity_uncertain"` |
| **QA / Revisão Humana** | Fila de eventos que o analista precisa conferir antes de publicar | `qa.reviewed`, `qa.flag` |
| **Análise Tática UEFA Pro** | Relatório estruturado estritamente ancorado no JSON de eventos | `analyst.py` / `summarize_telemetry()` |

---

## 2. Escopo do Produto: MVP Obrigatório vs Diferenciais Futuros

### 2.1 Core PoC — Fase 1 (Este Repositório)
1. **Detecção e Rastreamento Comercialmente Seguro:** `RF-DETR-nano` (**Apache 2.0**) + `ByteTrack` (`supervision`, MIT) distinguindo/tratando `player`, `goalkeeper`, `referee` e `ball`.
2. **Separação de Times (CIE LAB + K-Means):** Recorte do tronco (metade superior da bbox), filtro de gramado (`a* < 0` em CIE LAB assinado) com guarda para camisas verdes (caso Palmeiras) e `KMeans(k=2)`.
3. **Gancho Modular de Camisa (Zero Alucinação):** Protocolo plugável de OCR; se confiança < limiar ou leitura ilegível, mantém `player_jersey: null` e `qa.flag = "identity_uncertain"`.
4. **Detecção de Toques/Posse:** Distância euclidiana centro-da-bola ↔ base/pés da bbox abaixo de limiar dinâmico por `N` frames consecutivos.
5. **Saída Estruturada `tm-football-1.1` + SQLite:** JSON por clipe + ingestão idempotente em `palmeiras_scout.db` para consultas acumuladas.
6. **Analista Tático UEFA Pro:** Pré-agregação determinística + validação anti-alucinação (suporte opcional a LLM via OmniRoute local `http://localhost:20128/v1`).

### 2.2 Diferenciais Competitivos (Fase 2 / Web SaaS)
- Player web (FastAPI + React/Next.js) com timeline de eventos clicáveis (`video_time_s`) e revisão humana em 1 clique.
- Exportação ONNX / WebGPU / quantização INT8 e `frame_stride` adaptativo para derrubar custo de GPU na nuvem.
- Processamento ao vivo (HLS/RTMP) com fila assíncrona e resumo em tempo real para comentaristas.
- Fine-tuning de detector 4-classes próprio (`player`, `goalkeeper`, `referee`, `ball`) em dataset de futebol brasileiro.

### 2.3 Fora de Escopo Inicial (Anti-Escopo Fase 1)
- Interface web completa, billing/login, streaming ao vivo RTSP/HLS e rastreamento de homografia/coordenadas métricas reais em metros (Fase 2).
- Uso de modelos **AGPL-3.0** (como Ultralytics YOLOv8/v11 padrão) sem licença comercial — risco jurídico direto para SaaS fechado.

---

## 3. Análise de Concorrentes & Lacunas de Mercado

| Concorrente no Brasil | Pontos Fortes | Principais Dores / Lacunas | Nossa Oportunidade (GFZ) |
| :--- | :--- | :--- | :--- |
| **Wyscout / Hudl** | Base global gigantesca e ecossistema consolidado | Licenciamento caro em dólar, inviável para clubes pequenos e criadores | Preço acessível em reais com arquitetura leve (Apache 2.0 + `frame_stride` + LLM enxuta) |
| **LongoMatch / Nacsport** | Marcação de vídeo acessível e painéis táticos | Trabalho majoritariamente manual (horas tagueando clipes) | Pré-marcação automática com fila de QA focada só em lances incertos |
| **Footure** | Referência em metodologia, cursos e cultura analítica | Consultoria/conteúdo, não é pipeline CV barato automatizado | Ferramenta prática que acelera o dia a dia de quem aplica metodologia tática |

---

## 4. Perfis de Acesso & Fluxos Principais (Visão SaaS Fase 2)

### 4.1 Perfis de Acesso (RBAC Futuro)
- **Administrador / Sócio GFZ:** gestão de planos, quotas de processamento de vídeo, chaves de LLM e métricas de custo por minuto processado.
- **Treinador / Analista de Clube:** upload de jogos/clipes, revisão de `identity_uncertain`, exportação de relatórios e banco histórico do elenco.
- **Comentarista / Criador:** ingestão de cortes/transmissões, visualização rápida de posse/setores e resumo tático anti-alucinação para transmissões.

### 4.2 Fluxo Crítico (Fase 1 PoC)
1. **Entrada:** clipe `.mp4` local em `data/videos/`.
2. **Processamento CV:** `RFDETRNano` (FP16 + `frame_stride`) → `ByteTrack` (humanos) + tracker de bola → `TeamClassifier` (LAB + K-Means) → `NullSafeJerseyResolver` → `BallTouchDetector`.
3. **Persistência:** exporta JSON `tm-football-1.1` e ingere no SQLite `palmeiras_scout.db`.
4. **Análise Tática:** gera relatório `.md` estritamente ancorado no JSON, com auditoria anti-alucinação e lista de `identity_uncertain`.

---

## 5. Modelagem Conceitual de Dados

### 5.1 Entidades Centrais (`tm-football-1.1` + SQLite)
- **`matches`**: `match_id`, `video_file`, `video_fps`, `coordinate_system_json`, `schema_version`, `ingested_at`.
- **`events`**: `event_id`, `match_id` (FK), `frame`, `video_time_s`, `team`, `player_jersey` (`NULL` permitido), `player_role` (`goalkeeper | outfield`), `event_group`, `sub_event`, `outcome`, `start_x`, `start_y`, `related_event_ids_json`, `qa_reviewed`, `qa_flag`.

### 5.2 Máquina de Estados de Um Job de Vídeo (Web Fase 2)
```text
[Uploaded] ──> [Queued] ──> [Detecting/Tracking] ──> [Events Exported] ──> [Analyst Ready] ──> [Human QA Reviewed]
                                  │
                                  └──> [Failed / OOM Fallback CPU]
```

---

## 6. Integrações Típicas & Ecossistema de APIs Brasileiras (Fase 2)
| Categoria | Provedores Recomendados | Finalidade |
| :--- | :--- | :--- |
| **Pagamentos / Pix** | Asaas, Mercado Pago, Efí | Assinaturas mensais acessíveis via Pix recorrente/cartão |
| **LLM / Análise** | OmniRoute local (`localhost:20128/v1`), Gemini API | Síntese tática em cima de JSON pré-agregado (baixo custo de tokens) |
| **Consulta Fiscal** | BrasilAPI / ViaCEP | Dados cadastrais para NFS-e de assinatura |

---

## 7. Conformidade Legal, Fisco & Compliance Brasileiro
- **Licenças de Software (Crítico para SaaS Comercial):** proibido distribuir SaaS fechado com pesos/código AGPL-3.0 sem licença comercial; PoC padronizada em **RF-DETR-nano (Apache 2.0)**, **Supervision (MIT)**, **OpenCV (Apache 2.0)** e **scikit-learn (BSD)**.
- **Tributação (hipótese a validar com contador):** emissão de NFS-e padrão nacional / Simples Nacional (Anexo III/V com Fator R) para assinaturas SaaS.
- **LGPD & Direitos de Transmissão/Imagem:**
  - Não redistribuir vídeo protegido de terceiros; o usuário processa seus próprios arquivos/links sob sua responsabilidade de direitos autorais.
  - Minimizar dados pessoais na base analítica (identificação por número de camisa/papel, não reconhecimento facial biométrico).

---

## 8. Diretrizes Técnicas & Casos de Borda para IAs Desenvolvedoras

> [!WARNING]
> **Armadilhas críticas de Visão Computacional & LLM neste domínio:**
1. **Offset `+128` do CIE LAB no OpenCV (`uint8`):** `cv2.cvtColor(..., cv2.COLOR_BGR2LAB)` desloca `a` e `b` por `+128`. Sempre converta para `float32` (`a* = lab[:,:,1] - 128.0`) antes de filtrar `a* < 0`.
2. **Camisa Verde (Caso Palmeiras):** filtrar `a* < 0` pode apagar o tronco inteiro de um time verde. Implemente guarda de miolo/delta-E relativa à mediana do gramado quando restarem poucos pixels.
3. **IDs de Classe COCO no RF-DETR:** nunca hardcode `0` vs `1` ou `32` vs `37`. Leia `model.class_names` dinamicamente e mapeie por nome normalizado.
4. **ByteTrack em Bola:** a bola tem `IoU = 0` entre frames em chutes rápidos; não deixe o ByteTrack descartá-la. Use associação por maior confiança/proximidade + interpolação linear curta (`max_ball_gap = 2`).
5. **GPU Doméstica (RTX 3050 4 GB):** use `torch.inference_mode()` + `autocast(float16)` + `try/except OutOfMemoryError` com fallback CPU transparente.
6. **Zero Alucinação na LLM:** nunca passe frames brutos ou peça à LLM para "contar passes"; pré-agregue em Python e valide o texto gerado (`validate_report_against_json`).

---

## 9. Checklist de Validação com o Trio GFZ (e Primeiros Usuários)
- [ ] Qual resolução/FPS padrão dos clipes reais de teste (720p30 vs 1080p60)?
- [ ] Qual `frame_stride` mantém precisão aceitável em passes rápidos de câmera aberta?
- [ ] Qual provedor/custo de OCR será adotado na Fase 2 (ex: PARSeq / PaddleOCR / EasyOCR acionado só no evento)?
- [ ] Qual faixa de preço mensal faz sentido para treinadores de base/Série D e comentaristas independentes?
