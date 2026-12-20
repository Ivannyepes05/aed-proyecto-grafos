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
#include "motor.hpp"

int main() {
    ios::sync_with_stdio(false);
    cout.precision(15);
    Grafo g; string line;
    while (getline(cin, line)) {
        istringstream ss(line); string cmd; ss >> cmd;
        if (cmd == "LOAD") {
            string f; getline(ss >> ws, f);      // la ruta puede tener espacios
            if (g.cargar(f)) cout << "OK " << g.n << " " << g.arcos.size() << "\n"; else cout << "ERR no se puede leer " << f << "\n";
        } else if (cmd == "FACTORS") {
            for (int i = 0; i < NCLASES; i++) ss >> g.factor[i];
            g.recalcularTodo(); cout << "OK\n";
        } else if (cmd == "BLOCK") {
            int a, b; ss >> a >> b;
            if (a >= 0 && a < (int)g.arcos.size()) { g.bloqueado[a] = b; g.recalcular(a); cout << "OK\n"; } else cout << "ERR arco\n";
        } else if (cmd == "SNAP") {
            double la, lo; ss >> la >> lo;
            Snap s = snap(g, la, lo);
            cout << "SNAP " << s.arco << " " << s.t << " " << s.lat << " " << s.lon << " " << s.dist << "\n";
        } else if (cmd == "ROUTE") {
            int ta, k; double tt; ss >> ta >> tt >> k;
            vector<Fuente> fs;
            for (int i = 0; i < k; i++) { string l2; getline(cin, l2); istringstream s2(l2); Fuente f; s2 >> f.id >> f.arco >> f.t; fs.push_back(f); }
            for (auto& R : ruta(g, ta, tt, fs)) {
                cout << "RES " << R.id << " " << R.eta << " " << R.salida << " " << R.directo << " " << R.arcos.size();
                for (int a : R.arcos) cout << " " << a;
                cout << "\n";
            }
        } else if (cmd == "QUIT") break;
        cout.flush();
    }
}
