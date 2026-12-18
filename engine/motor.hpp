// ============================================================================
//  MOTOR DE GRAFOS (C++)  -  Sistema de asignacion de ambulancias 112
//
//  Proceso persistente que habla con Python por stdin/stdout (una orden por linea):
//    LOAD <fichero>                    -> OK <n> <m>
//    FACTORS f0 f1 f2 f3 f4 f5         -> OK          (multiplicador de tiempo por clase de via)
//    BLOCK <arco> <0|1>                -> OK          (corta / reabre un arco dirigido)
//    SNAP <lat> <lon>                  -> SNAP <arco> <t> <lat> <lon> <dist_m>
//    ROUTE <arco_dest> <t_dest> <k>    + k lineas "<id> <arco> <t>"
//                                      -> k lineas "RES <id> <eta_s|-1> <nodo_salida> <arco_directo|-1> <narcos> <a1> ..."
//    QUIT
//
//  Modelo (TEORIA DE GRAFOS):
//   - Vertices = intersecciones; arcos DIRIGIDOS = tramos de via (una calle de doble sentido son 2 arcos).
//   - Peso del arco = tiempo de recorrido en segundos = longitud / velocidad * factor_clase.
//   - Una posicion NO es un vertice: es (arco, t) con t in [0,1] = fraccion recorrida del arco.
//   - ROUTE hace UN Dijkstra sobre el grafo INVERTIDO partiendo de la emergencia: dist[x] = tiempo minimo
//     de x a la emergencia. Con eso se obtiene la ETA de TODAS las ambulancias a la vez (equivale a un
//     Dijkstra desde cada ambulancia, pero cuesta O((V+E) log V) en total y no O(k (V+E) log V)).
// ============================================================================
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <queue>
#include <sstream>
#include <string>
#include <vector>
using namespace std;

static const double INF = numeric_limits<double>::infinity();
static const int NCLASES = 6;
static const double PI = 3.14159265358979323846;   // PI no es estandar (falla con -std=c++17 en MinGW)

struct Arco { int u, v; double len, kmh; int clase; };

struct Grafo {
    int n = 0;
    vector<double> lat, lon;
    vector<Arco> arcos;
    vector<vector<int>> radj;     // arcos ENTRANTES de cada vertice (grafo invertido)
    vector<vector<int>> ady;      // arcos SALIENTES de cada vertice (grafo original)
    double vmax = 0;              // velocidad maxima de la red (m/s): heuristica admisible de A*
    vector<int> rev;              // arco inverso (v->u) si existe, -1 si la via es de un solo sentido
    vector<double> w;             // peso actual (s); INF si el arco esta cortado
    double factor[NCLASES] = {1, 1, 1, 1, 1, 1};
    vector<char> bloqueado;

    void recalcular(int a) {
        const Arco& x = arcos[a];
        w[a] = bloqueado[a] ? INF : x.len / (x.kmh / 3.6) * factor[x.clase];
    }
    void recalcularTodo() { for (size_t a = 0; a < arcos.size(); a++) recalcular(a); }

    bool cargar(const string& f) {
        ifstream in(f);
        if (!in) return false;
        int m; in >> n >> m;
        lat.assign(n, 0); lon.assign(n, 0);
        for (int i = 0; i < n; i++) in >> lat[i] >> lon[i];
        arcos.resize(m);
        radj.assign(n, {}); ady.assign(n, {}); vmax = 0;
        for (int i = 0; i < m; i++) {
            Arco& a = arcos[i];
            in >> a.u >> a.v >> a.len >> a.kmh >> a.clase;
            if (a.kmh <= 0) a.kmh = 30;
            if (a.clase < 0 || a.clase >= NCLASES) a.clase = NCLASES - 1;
            radj[a.v].push_back(i); ady[a.u].push_back(i);
            vmax = max(vmax, a.kmh / 3.6);
        }
        // arco inverso: entre los arcos v->u elegimos el mas corto
        rev.assign(m, -1);
        map<pair<int, int>, int> idx;
        for (int i = 0; i < m; i++) {
            auto k = make_pair(arcos[i].u, arcos[i].v);
            auto it = idx.find(k);
            if (it == idx.end() || arcos[i].len < arcos[it->second].len) idx[k] = i;
        }
        for (int i = 0; i < m; i++) {
            auto it = idx.find(make_pair(arcos[i].v, arcos[i].u));
            if (it != idx.end()) rev[i] = it->second;
        }
        bloqueado.assign(m, 0); w.assign(m, 0);
        recalcularTodo();
        return true;
    }
};

// ---------- localizacion del tramo mas cercano (proyeccion sobre cada arco) ----------
struct Snap { int arco; double t, lat, lon, dist; };

Snap snap(const Grafo& g, double lat, double lon) {
    const double kLat = 110574.0, kLon = 111320.0 * cos(lat * PI / 180.0);
    Snap best{-1, 0, 0, 0, INF};
    for (size_t i = 0; i < g.arcos.size(); i++) {
        const Arco& a = g.arcos[i];
        double ax = (g.lon[a.u] - lon) * kLon, ay = (g.lat[a.u] - lat) * kLat;
        double bx = (g.lon[a.v] - lon) * kLon, by = (g.lat[a.v] - lat) * kLat;
        double dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
        double t = l2 > 0 ? max(0.0, min(1.0, -(ax * dx + ay * dy) / l2)) : 0.0;
        double px = ax + t * dx, py = ay + t * dy, d = sqrt(px * px + py * py);
        if (d < best.dist) best = {(int)i, t, lat + py / kLat, lon + px / kLon, d};
    }
    return best;
}

struct Fuente { long id; int arco; double t; };
struct Resultado { long id; double eta; int salida; int directo; vector<int> arcos; };

// ---------- DIJKSTRA sobre el grafo invertido, partiendo de la emergencia ----------
vector<Resultado> ruta(const Grafo& g, int ta, double tt, const vector<Fuente>& fuentes, long* expandidos = nullptr) {
    const vector<double>& w = g.w;
    vector<double> dist(g.n, INF);
    vector<int> sig(g.n, -1);          // sig[x] = arco que sale de x en el camino minimo hacia la emergencia
    typedef pair<double, int> P;
    priority_queue<P, vector<P>, greater<P>> pq;
    auto init = [&](int x, double d) { if (d < dist[x]) { dist[x] = d; pq.push({d, x}); } };

    // La emergencia esta en el arco ta a fraccion tt: se entra por u (recorriendo parte de ta)
    // o, si la via tiene sentido contrario, por v recorriendo parte del arco inverso.
    int r = g.rev[ta];
    if (w[ta] < INF) init(g.arcos[ta].u, tt * w[ta]);
    if (r >= 0 && w[r] < INF) init(g.arcos[ta].v, (1 - tt) * w[r]);

    while (!pq.empty()) {
        auto [d, x] = pq.top(); pq.pop();
        if (d > dist[x]) continue;
        if (expandidos) (*expandidos)++;
        for (int id : g.radj[x]) {                 // arcos que ENTRAN en x  <=> arcos salientes en el grafo invertido
            if (w[id] == INF) continue;
            int y = g.arcos[id].u;
            double nd = d + w[id];
            if (nd < dist[y]) { dist[y] = nd; sig[y] = id; pq.push({nd, y}); }
        }
    }

    // posiciones "objetivo" para el caso de que ambulancia y emergencia esten en el mismo tramo
    vector<pair<int, double>> objetivos;
    if (w[ta] < INF) objetivos.push_back({ta, tt});
    if (r >= 0 && w[r] < INF) objetivos.push_back({r, 1 - tt});

    vector<Resultado> out;
    for (const Fuente& f : fuentes) {
        int b = f.arco, rb = g.rev[b];
        double best = INF; int salida = -1, directo = -1;
        // salir hacia delante por el final del arco b
        if (w[b] < INF && dist[g.arcos[b].v] < INF) {
            double c = (1 - f.t) * w[b] + dist[g.arcos[b].v];
            if (c < best) { best = c; salida = g.arcos[b].v; directo = -1; }
        }
        // o dar la vuelta (solo si existe el sentido contrario) y salir por el inicio
        if (rb >= 0 && w[rb] < INF && dist[g.arcos[b].u] < INF) {
            double c = f.t * w[rb] + dist[g.arcos[b].u];
            if (c < best) { best = c; salida = g.arcos[b].u; directo = -1; }
        }
        // mismo tramo: la ambulancia llega sin pasar por ningun vertice
        vector<pair<int, double>> pos = {{b, f.t}};
        if (rb >= 0) pos.push_back({rb, 1 - f.t});
        for (auto& p : pos) for (auto& o : objetivos)
            if (p.first == o.first && p.second <= o.second + 1e-12 && w[p.first] < INF) {
                double c = (o.second - p.second) * w[p.first];
                if (c < best) { best = c; salida = -1; directo = p.first; }
            }
        Resultado R{f.id, best == INF ? -1.0 : best, salida, directo, {}};
        if (best < INF && directo < 0) {
            int x = salida;
            while (sig[x] != -1) { R.arcos.push_back(sig[x]); x = g.arcos[sig[x]].v; }
        }
        out.push_back(R);
    }
    return out;
}

