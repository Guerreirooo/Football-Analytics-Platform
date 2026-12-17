from string import Template

TURF = "#1B4B33"      
TURF_LIGHT = "#22593D"
CHALK = "#F1F5EE"  
INK = "#17222D"      
YELLOW = "#F2C53D"   
RED = "#C9372C"      
LINE = "#D5DBD8"      
MUTED = "#5A6772"     

TEAM_COLORS = [CHALK, YELLOW, "#7CC0F0", "#F28B6E", "#C7A6F0", "#FFB3C7"]

_CSS = """
<style>
[data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 2.4rem; }

/* A corrida: o painel de relva */
.st-key-race { background: $TURF; border-radius: 6px; padding: 1.5rem 1.75rem 0.75rem; margin-bottom: 0.5rem; }
.race-title { font-family: 'Big Shoulders Display', sans-serif; font-weight: 800; font-size: 2.1rem;
              line-height: 1.06; color: $CHALK; margin: 0 0 0.35rem; }
.race-sub { color: $CHALK; opacity: 0.75; font-size: 0.95rem; margin: 0 0 0.5rem; }

/* A classificação */
.lt-wrap { overflow-x: auto; }
.lt { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.95rem; }
.lt caption { position: absolute; left: -9999px; }
.lt th { text-align: right; font-weight: 600; font-size: 0.8rem; color: $MUTED;
         padding: 0.35rem 0.55rem; border-bottom: 2px solid $INK; }
.lt th.team, .lt td.team { text-align: left; }
.lt td { padding: 0.45rem 0.55rem; text-align: right; border-bottom: 1px solid $LINE; }
.lt td.pos { width: 2.4rem; font-weight: 600; padding-left: 0.85rem;
             box-shadow: inset 4px 0 0 var(--zone, transparent); }
.lt td.team { white-space: nowrap; font-weight: 500; }
.lt td.team img, .lt td.team .no-crest { display: inline-block; width: 20px; height: 20px;
             margin-right: 0.65rem; vertical-align: -5px; object-fit: contain; }
.lt td.pts { position: relative; font-weight: 700; min-width: 4.4rem; }
.lt td.pts .bar { position: absolute; left: 0.55rem; bottom: 0.2rem; height: 3px;
                  background: $TURF; opacity: 0.85; max-width: calc(100% - 1.1rem); }
.lt tr.zone-leader { --zone: $YELLOW; }
.lt tr.zone-bottom { --zone: $RED; }
.lt tbody tr:hover { background: rgba(27, 75, 51, 0.07); }

/* Resultados da época */
.split { display: flex; height: 14px; border-radius: 2px; overflow: hidden; margin: 0.35rem 0 0.5rem; }
.split span { display: block; height: 100%; }
.sp-h { background: $TURF; }
.sp-d { background: #C4CCC8; }
.sp-a { background: $INK; }
.split-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; font-size: 0.85rem; color: $MUTED; }
.split-legend i { display: inline-block; width: 0.7rem; height: 0.7rem; border-radius: 1px;
                  margin-right: 0.35rem; vertical-align: -1px; }

/* Uma equipa e comparação */
.team-head { display: flex; align-items: center; gap: 0.8rem; margin: 0.25rem 0 0.5rem; }
.team-head img, .team-head .no-crest { width: 44px; height: 44px; object-fit: contain; }
.team-head span.name { font-family: 'Big Shoulders Display', sans-serif; font-weight: 800;
                       font-size: 2.2rem; line-height: 1; }
.vs { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
.vs th { width: 34%; padding: 0.2rem 0.6rem 0.8rem; text-align: center;
         font-family: 'Big Shoulders Display', sans-serif; font-weight: 800; font-size: 1.8rem; line-height: 1; }
.vs th img, .vs th .no-crest { display: inline-block; width: 28px; height: 28px; margin-right: 0.5rem;
                               vertical-align: -5px; object-fit: contain; }
.vs td { padding: 0.5rem 0.6rem; text-align: center; border-bottom: 1px solid $LINE; }
.vs td.label { width: 32%; color: $MUTED; font-size: 0.9rem; }
.vs td.best { font-weight: 700; color: $TURF; background: rgba(27, 75, 51, 0.09); }

@media (max-width: 700px) {
  .race-title { font-size: 1.6rem; }
  .lt .hide-sm { display: none; }
  .vs th { font-size: 1.3rem; }
}
</style>
"""

APP_CSS = Template(_CSS).substitute(
    TURF=TURF, CHALK=CHALK, INK=INK, YELLOW=YELLOW, RED=RED, LINE=LINE, MUTED=MUTED
)