/**
 * IMS Projekt T9: Preprava, uprava a skladovani ropy a zemniho plynu
 * Diskretni simulacni model zasobovani Ceske republiky zemnim plynem (SIMLIB/C++)
 *
 * Modelovy cas: 1.0 = 1 den (plynarensky rok = 365 dni, den 0 = 1. dubna)
 * Energeticke jednotky: GWh (objemy zasobniku a nadrzi), GWh/den (toky a spotreba)
 *
 * Zdroje parametru: ERU (2024-2025), GIE AGSI+ (2026), MND Energy Storage (2026),
 *                   NET4GAS, CEZ LNG, GIIGNL (2024), CHMU (1991-2020), STORK II
 */

#include <iostream>
#include <fstream>
#include <iomanip>
#include <vector>
#include <string>
#include <cmath>
#include <algorithm>
#include <cstring>
#include "simlib.h"

// ============================================================================
// Pomocne bezpecne funkce nad SIMLIB generatory (zadne cizi RNG!)
// ============================================================================
static double PositiveNormal(double mean, double stddev, double min_val) {
    double val;
    do {
        val = Normal(mean, stddev);
    } while (val < min_val);
    return val;
}

static double ClampedNormal(double mean, double stddev, double min_val, double max_val) {
    double val;
    do {
        val = Normal(mean, stddev);
    } while (val < min_val || val > max_val);
    return val;
}

// ============================================================================
// Konfigurace simulace (ovladatelna z prikazove radky pro vsechny experimenty)
// ============================================================================
struct SimConfig {
    long seed = 42;
    double sim_days = 365.0;
    int start_day_of_gas_year = 0; // 0 = 1. dubna, 183 = 1. rijna, 275 = 1. ledna

    // Podzemni zasobniky plynu CR (bez D. Bojanovic: 38 360 GWh, 638 GWh/d, 491 GWh/d)
    double pzp_capacity = 38360.0;       // GWh (38.36 TWh)
    double pzp_init_fill = 0.35;         // 35 % na zacatku dubna (1. 4.)
    double pzp_max_withdrawal = 638.0;   // GWh/d pri 100 % tlaku
    double pzp_max_injection = 491.0;    // GWh/d
    int pzp_pump_units = 8;              // pocet tezby/kompresorovych jednotek PZP
    bool pzp_pressure_curve = true;      // realisticky pokles vykonu s klesajicim tlakem

    // Konfigurace vstupnich bran
    // Rezim "cz" = 3 realisticke brany CR (Brandov 120, LNG 90, Lanzhot/Waidhaus 60)
    // Rezim "gates" = N nezavislych potrubnich bran se stejnou celkovou kapacitou
    // Rezim "lng_only_compare" = porovnani potrubi vs LNG
    std::string mode = "cz";
    double total_import_cap = 225.0;     // GWh/d celkova efektivni kapacita (v rezimu gates)
    int num_gates = 3;                   // pocet nezavislych bran (v rezimu gates)

    // Parametry pro rezim "cz"
    double cap_brandov = 105.0;          // GWh/d (hlavni SZ potrubi z DE)
    double cap_lng = 75.0;               // GWh/d (LNG Eemshaven/Stade pro CR)
    double cap_lanzhot = 45.0;           // GWh/d (JV/zapadni potrubi Lanzhot/Waidhaus)
    double cap_extra_gate = 0.0;         // GWh/d (volitelna 4. investicni brana)

    // Parametry LNG terminalu
    bool lng_as_pipeline = false;        // pro Exp 4: nahradit LNG stejne velkym potrubim
    double lng_tank_capacity = 2500.0;   // GWh (vyrovnavaci nadrze terminalu)
    double lng_tank_init = 1800.0;       // GWh
    double lng_tanker_cargo = 1050.0;    // GWh (~160 tis. m3 LNG)
    double lng_delay_mean = 2.5;         // prumerne zpozdeni tankeru (dny, Exponential)
    double lng_unload_mean = 1.25;       // doba vykladky tankeru u kotviste (30 h; GIIGNL: 24-36 h)
    int lng_berths = 1;                  // pocet kotvist
    int lng_vaporizers = 3;              // pocet odparovacich jednotek

    // Nahodne poruchy a vypadky
    bool enable_comp_failures = true;    // poruchy kompresorovych stanic / cerpadel / odparovacu
    double comp_mtbf = 90.0;             // prumerna doba mezi poruchami jedne jednotky (dny)
    double comp_mttr = 2.0;              // prumerna doba opravy jednotky (dny)

    bool enable_random_outages = false;  // nahodne vypadky celych tras
    double route_mtbf = 180.0;           // prumerna doba mezi vypadky trasy (dny)
    double route_mttr = 14.0;            // prumerna doba vypadku trasy (dny)

    // Planovane scenarove vypadky (pro Exp 1 a Exp 5)
    // Index trasy: 0 = Brandov (nebo Brana 0), 1 = LNG (nebo Brana 1), 2 = Lanzhot (nebo Brana 2)
    int outage1_route = -1;
    double outage1_start = 0.0;
    double outage1_duration = 0.0;

    int outage2_route = -1;
    double outage2_start = 0.0;
    double outage2_duration = 0.0;

    // Extremni mrazova vlna (pro test vykonu vytlaceni PZP)
    double frost_start = -1.0;
    double frost_duration = 0.0;
    double frost_temp_delta = 0.0;       // napr. -10.0 C navic oproti normalu

    // Vystup
    std::string trace_file = "";         // volitelny CSV soubor s dennim prubehem
    bool summary_csv = false;            // vypis jednoho radku CSV na stdout
};

// ============================================================================
// Datove struktury pro trasy a globalni stav modelu
// ============================================================================
struct ImportRoute {
    int id;
    std::string name;
    bool is_lng;
    double max_capacity;          // GWh/den
    int num_units;                // pocet kompresorovych stanic / odparovacich jednotek
    Store* units_store = nullptr; // SIMLIB Store reprezentujici jednotky (porucha zabere 1 jednotku)
    bool route_down = false;      // uplny vypadek trasy
    double total_delivered = 0.0; // kumulativne dodano (GWh)
    double last_day_flow = 0.0;   // tok v poslednim dni (GWh/d)
};

static SimConfig cfg;
static std::vector<ImportRoute> routes;

// SIMLIB obsluzne zdroje pro LNG terminal a PZP
static Store* lng_berths_store = nullptr;
static Store* pzp_pumps_store = nullptr;

// Stavove veliciny
static double pzp_level = 0.0;
static double lng_tank_level = 0.0;
static double temp_anomaly = 0.0; // AR(1) teplotni odchylka

// Metriky a SIMLIB statistiky
static Stat stat_pzp_fill_pct("Napln PZP [%]");
static Stat stat_daily_demand("Denni spotreba [GWh/d]");
static Stat stat_daily_deficit("Denni deficit [GWh/d]");
static Stat stat_tanker_wait("Cekani LNG tankeru na kotviste [dny]");
static Stat stat_lng_tank_pct("Napln LNG nadrze [%]");

static double total_demand = 0.0;
static double total_supplied = 0.0;
static double total_deficit = 0.0;
static double max_daily_deficit = 0.0;
static int deficit_days = 0;
static int volume_deficit_days = 0;  // deficit zpusobeny prazdnym PZP (< 1 % naplne)
static int power_deficit_days = 0;   // deficit zpusobeny limitem vytlaceni (PZP ma plyn, ale nestiha vykon!)
static double min_pzp_level = 1e18;
static double first_deficit_day = -1.0;
static int tankers_arrived = 0;
static int tankers_delayed_queue = 0;
static double lng_starvation_days = 0.0; // dny, kdy LNG terminal nemel v nadrzi dost plynu

static std::ofstream trace_out;

// ============================================================================
// Teplotni model CR (CHMU 1991-2020 mesicni normaly, index 0 = duben)
// ============================================================================
// Mesice od dubna: Dub, Kve, Cvn, Cvc, Srp, Zar, Rij, Lis, Pro, Led, Uno, Bre
static const double CHMU_NORMALS_FROM_APR[12] = {
    8.5, 13.1, 16.5, 18.3, 17.9, 13.0, 8.2, 3.5, -0.5, -1.4, -0.4, 3.2
};

static double GetNormalTemperature(int gas_year_day) {
    int d = ((gas_year_day % 365) + 365) % 365;
    double month_pos = (d / 365.0) * 12.0;
    int m0 = static_cast<int>(std::floor(month_pos)) % 12;
    int m1 = (m0 + 1) % 12;
    double frac = month_pos - std::floor(month_pos);
    return CHMU_NORMALS_FROM_APR[m0] * (1.0 - frac) + CHMU_NORMALS_FROM_APR[m1] * frac;
}

// Denni spotreba CR [GWh/den] kalibrovana na ERU 2024-2025
static double ComputeDailyDemand(double temp_c) {
    // Zakladni neteplotni spotreba ~80 GWh/d, topna mez 15 C, sklon +17.1 GWh/d na 1 C
    double base_demand = 80.0;
    double heating_deg = std::max(0.0, 15.0 - temp_c);
    double expected = base_demand + heating_deg * 17.1;
    // Drobna nahodna odchylka (prumysl, vikend/pracovni den) ~ Normal(1.0, 0.03)
    double noise = ClampedNormal(1.0, 0.03, 0.85, 1.15);
    return expected * noise;
}

// ============================================================================
// SIMLIB Procesy: poruchy jednotek, vypadky tras, LNG tankery
// ============================================================================

// Proces poruchy jedne jednotky (kompresorove stanice, odparovace nebo cerpadla PZP)
class UnitFailureProcess : public Process {
    Store* target_store;
    double mtbf;
    double mttr;
public:
    UnitFailureProcess(Store* st, double mtbf_d, double mttr_d)
        : target_store(st), mtbf(mtbf_d), mttr(mttr_d) {}

    void Behavior() override {
        while (true) {
            Wait(Exponential(mtbf));
            Enter(*target_store, 1);
            Wait(Exponential(mttr));
            Leave(*target_store, 1);
        }
    }
};

// Proces nahodnych vypadku cele trasy
class RandomRouteOutageProcess : public Process {
    int route_idx;
    double mtbf;
    double mttr;
public:
    RandomRouteOutageProcess(int idx, double mtbf_d, double mttr_d)
        : route_idx(idx), mtbf(mtbf_d), mttr(mttr_d) {}

    void Behavior() override {
        while (true) {
            Wait(Exponential(mtbf));
            routes[route_idx].route_down = true;
            Wait(Exponential(mttr));
            routes[route_idx].route_down = false;
        }
    }
};

// Proces planovaneho scenaroveho vypadku trasy (Exp 1 a Exp 5)
class ScheduledOutageProcess : public Process {
    int route_idx;
    double start_t;
    double dur_t;
public:
    ScheduledOutageProcess(int idx, double start_time, double duration)
        : route_idx(idx), start_t(start_time), dur_t(duration) {}

    void Behavior() override {
        if (start_t > Time) {
            Wait(start_t - Time);
        }
        if (route_idx >= 0 && route_idx < static_cast<int>(routes.size())) {
            routes[route_idx].route_down = true;
            Wait(dur_t);
            routes[route_idx].route_down = false;
        }
    }
};

// Proces LNG tankeru: zpozdeni na mori -> fronta u kotviste -> vykladka do nadrze terminalu
class LNGTanker : public Process {
    double cargo;
    int lng_route_idx;
public:
    LNGTanker(double cargo_gwh, int r_idx) : cargo(cargo_gwh), lng_route_idx(r_idx) {}

    void Behavior() override {
        // Nahodne zpozdeni na mori / pocasi (Exponential)
        if (cfg.lng_delay_mean > 0.0) {
            Wait(Exponential(cfg.lng_delay_mean));
        }

        tankers_arrived++;
        double arrival_t = Time;
        if (lng_berths_store->Full()) {
            tankers_delayed_queue++;
        }

        // Cekani na volne kotviste (SIMLIB Store fronta)
        Enter(*lng_berths_store, 1);
        stat_tanker_wait(Time - arrival_t);

        // Cekani, pokud je nadrz terminalu prilis plna (max. 10 dni, pak odpluje/presmeruje)
        double unload_time = PositiveNormal(cfg.lng_unload_mean, 0.2, 0.5);
        Wait(unload_time);

        // Doplneni nadrze terminalu (pokud neni trasa LNG odriznuta od pristavu)
        if (lng_route_idx >= 0 && !routes[lng_route_idx].route_down) {
            lng_tank_level = std::min(cfg.lng_tank_capacity, lng_tank_level + cargo);
        }

        Leave(*lng_berths_store, 1);
    }
};

// Proces cizich LNG tankeru sdilejicich stejne kotviste terminalu (Eemshaven: CR ma 3/8 kapacity)
class BackgroundLNGTanker : public Process {
    void Behavior() override {
        Enter(*lng_berths_store, 1);
        Wait(PositiveNormal(cfg.lng_unload_mean, 0.2, 0.5));
        Leave(*lng_berths_store, 1);
    }
};

class BackgroundTankerGenerator : public Event {
    double mean_interval;
public:
    BackgroundTankerGenerator(double inter) : mean_interval(inter) {}
    void Behavior() override {
        (new BackgroundLNGTanker)->Activate();
        Activate(Time + Exponential(mean_interval));
    }
};

// Generator prichodu LNG tankeru dle planovaneho intervalu
class LNGTankerGenerator : public Event {
    double interval;
    int lng_route_idx;
public:
    LNGTankerGenerator(double inter_arrival, int r_idx)
        : interval(inter_arrival), lng_route_idx(r_idx) {}

    void Behavior() override {
        (new LNGTanker(cfg.lng_tanker_cargo, lng_route_idx))->Activate();
        Activate(Time + interval);
    }
};

// ============================================================================
// Hlavni denni bilancni udalost (SHO krok = 1 den)
// ============================================================================
class DailyBalanceEvent : public Event {
    int day_counter = 0;

    void Behavior() override {
        int gas_day = (cfg.start_day_of_gas_year + day_counter) % 365;
        double norm_t = GetNormalTemperature(gas_day);

        // AR(1) teplotni odchylka (setrvacnost pocasi, mrazive vlny)
        temp_anomaly = 0.75 * temp_anomaly + Normal(0.0, 2.3);
        double actual_temp = norm_t + temp_anomaly;

        // Volitelna extremni mrazova vlna (pro stress-test vykonu PZP)
        if (cfg.frost_start >= 0.0 && Time >= cfg.frost_start &&
            Time < cfg.frost_start + cfg.frost_duration) {
            actual_temp += cfg.frost_temp_delta;
        }

        double demand = ComputeDailyDemand(actual_temp);
        stat_daily_demand(demand);
        total_demand += demand;

        // 1. Vypocet dostupneho denniho pritoku ze vsech vstupnich bran
        double total_import_avail = 0.0;
        for (auto& r : routes) {
            if (r.route_down) {
                r.last_day_flow = 0.0;
                continue;
            }
            // Pomer provozuschopnych kompresorovych/odparovacich jednotek
            double avail_units = static_cast<double>(r.units_store->Free());
            double unit_ratio = avail_units / static_cast<double>(r.num_units);
            double route_avail = r.max_capacity * unit_ratio;

            if (r.is_lng) {
                // LNG trasa je omezena i obsahem vyrovnavaci nadrze v terminalu
                if (lng_tank_level < route_avail) {
                    lng_starvation_days += 1.0;
                    route_avail = lng_tank_level;
                }
                lng_tank_level -= route_avail;
                stat_lng_tank_pct(100.0 * lng_tank_level / cfg.lng_tank_capacity);
            }

            r.last_day_flow = route_avail;
            r.total_delivered += route_avail;
            total_import_avail += route_avail;
        }

        // 2. Bilance se zasobniky PZP (vtlaceni prebytku / vytlaceni nedostatku)
        double balance = total_import_avail - demand;
        double pzp_flow = 0.0; // >0 vtlaceni, <0 vytlaceni
        double deficit = 0.0;

        double pzp_pumps_ratio = static_cast<double>(pzp_pumps_store->Free()) /
                                 static_cast<double>(cfg.pzp_pump_units);
        double fill_frac = (cfg.pzp_capacity > 0.0) ? (pzp_level / cfg.pzp_capacity) : 0.0;

        if (balance >= 0.0) {
            // Prebytek: vtlacime do PZP (omezeno vykonem vtlaceni a volnym objemem)
            double max_inj = cfg.pzp_max_injection * pzp_pumps_ratio;
            double free_vol = cfg.pzp_capacity - pzp_level;
            double injected = std::min({balance, max_inj, free_vol});
            pzp_level += injected;
            pzp_flow = injected;
            total_supplied += demand;
        } else {
            // Nedostatek: vytlacime z PZP
            double needed = -balance;
            double pressure_factor = 1.0;
            if (cfg.pzp_pressure_curve) {
                // Fyzikalni pokles tezby s klesajicim loziskovym tlakem
                pressure_factor = 0.15 + 0.85 * std::pow(std::max(0.0, fill_frac), 0.75);
            }
            double max_withd = cfg.pzp_max_withdrawal * pzp_pumps_ratio * pressure_factor;
            double withdrawn = std::min({needed, max_withd, pzp_level});

            pzp_level -= withdrawn;
            pzp_flow = -withdrawn;

            deficit = needed - withdrawn;
            total_supplied += (demand - deficit);

            if (deficit > 1e-6) {
                deficit_days++;
                total_deficit += deficit;
                if (deficit > max_daily_deficit) max_daily_deficit = deficit;
                if (first_deficit_day < 0.0) first_deficit_day = Time;

                // Rozliseni priciny deficitu: prazdny zasobnik vs. limit vykonu vytlaceni
                if (pzp_level <= 0.01 * cfg.pzp_capacity) {
                    volume_deficit_days++;
                } else {
                    power_deficit_days++;
                }
            }
        }

        // 3. Zaznam statistik
        if (pzp_level < min_pzp_level) min_pzp_level = pzp_level;
        stat_pzp_fill_pct(100.0 * pzp_level / cfg.pzp_capacity);
        stat_daily_deficit(deficit);

        if (trace_out.is_open()) {
            trace_out << day_counter << ","
                      << gas_day << ","
                      << std::fixed << std::setprecision(2)
                      << actual_temp << ","
                      << demand << ","
                      << total_import_avail << ","
                      << pzp_flow << ","
                      << pzp_level << ","
                      << (100.0 * pzp_level / cfg.pzp_capacity) << ","
                      << lng_tank_level << ","
                      << deficit << "\n";
        }

        day_counter++;
        if (Time + 1.0 < cfg.sim_days) {
            Activate(Time + 1.0);
        }
    }
};

// ============================================================================
// Parsovani argumentu prikazove radky
// ============================================================================
static void ParseArgs(int argc, char* argv[]) {
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto next_val = [&]() -> std::string {
            if (i + 1 < argc) return argv[++i];
            return "";
        };

        if (arg == "--seed") cfg.seed = std::stol(next_val());
        else if (arg == "--days") cfg.sim_days = std::stod(next_val());
        else if (arg == "--start-day") cfg.start_day_of_gas_year = std::stoi(next_val());
        else if (arg == "--mode") cfg.mode = next_val();
        else if (arg == "--pzp-cap") cfg.pzp_capacity = std::stod(next_val());
        else if (arg == "--pzp-init") cfg.pzp_init_fill = std::stod(next_val());
        else if (arg == "--pzp-withd") cfg.pzp_max_withdrawal = std::stod(next_val());
        else if (arg == "--no-pressure-curve") cfg.pzp_pressure_curve = false;
        else if (arg == "--num-gates") cfg.num_gates = std::stoi(next_val());
        else if (arg == "--total-cap") cfg.total_import_cap = std::stod(next_val());
        else if (arg == "--extra-gate") cfg.cap_extra_gate = std::stod(next_val());
        else if (arg == "--lng-as-pipeline") cfg.lng_as_pipeline = true;
        else if (arg == "--lng-delay") cfg.lng_delay_mean = std::stod(next_val());
        else if (arg == "--lng-tank") cfg.lng_tank_capacity = std::stod(next_val());
        else if (arg == "--no-comp-fail") cfg.enable_comp_failures = false;
        else if (arg == "--random-outages") cfg.enable_random_outages = true;
        else if (arg == "--route-mtbf") cfg.route_mtbf = std::stod(next_val());
        else if (arg == "--route-mttr") cfg.route_mttr = std::stod(next_val());
        else if (arg == "--outage1") {
            cfg.outage1_route = std::stoi(next_val());
            cfg.outage1_start = std::stod(next_val());
            cfg.outage1_duration = std::stod(next_val());
        }
        else if (arg == "--outage2") {
            cfg.outage2_route = std::stoi(next_val());
            cfg.outage2_start = std::stod(next_val());
            cfg.outage2_duration = std::stod(next_val());
        }
        else if (arg == "--frost") {
            cfg.frost_start = std::stod(next_val());
            cfg.frost_duration = std::stod(next_val());
            cfg.frost_temp_delta = std::stod(next_val());
        }
        else if (arg == "--trace") cfg.trace_file = next_val();
        else if (arg == "--csv") cfg.summary_csv = true;
    }
}

// ============================================================================
// Hlavni funkce
// ============================================================================
int main(int argc, char* argv[]) {
    ParseArgs(argc, argv);

    // Jednorazove nastaveni seedu SIMLIB generatoru (povinne!)
    RandomSeed(cfg.seed);

    // Inicializace stavu
    pzp_level = cfg.pzp_capacity * cfg.pzp_init_fill;
    min_pzp_level = pzp_level;
    lng_tank_level = std::min(cfg.lng_tank_init, cfg.lng_tank_capacity);

    lng_berths_store = new Store("LNG_Kotviste", cfg.lng_berths);
    pzp_pumps_store = new Store("PZP_Cerpadla", cfg.pzp_pump_units);

    // Sestaveni vstupnich bran dle zvoleneho rezimu
    if (cfg.mode == "cz") {
        routes.push_back({0, "VIP_Brandov", false, cfg.cap_brandov, 4, nullptr, false, 0.0, 0.0});
        routes.push_back({1, cfg.lng_as_pipeline ? "LNG_jako_Potrubi" : "LNG_Eemshaven",
                          !cfg.lng_as_pipeline, cfg.cap_lng, cfg.lng_vaporizers, nullptr, false, 0.0, 0.0});
        routes.push_back({2, "HPS_Lanzhot_Waidhaus", false, cfg.cap_lanzhot, 3, nullptr, false, 0.0, 0.0});
        if (cfg.cap_extra_gate > 0.0) {
            routes.push_back({3, "STORK_II_PL", false, cfg.cap_extra_gate, 3, nullptr, false, 0.0, 0.0});
        }
    } else if (cfg.mode == "gates") {
        double per_gate = cfg.total_import_cap / static_cast<double>(cfg.num_gates);
        for (int g = 0; g < cfg.num_gates; ++g) {
            routes.push_back({g, "Brana_" + std::to_string(g), false, per_gate, 3, nullptr, false, 0.0, 0.0});
        }
    }

    for (auto& r : routes) {
        r.units_store = new Store(("Jednotky_" + r.name).c_str(), r.num_units);
    }

    if (!cfg.trace_file.empty()) {
        trace_out.open(cfg.trace_file);
        trace_out << "day,gas_day,temp_c,demand_gwh,import_gwh,pzp_flow_gwh,pzp_level_gwh,pzp_pct,lng_tank_gwh,deficit_gwh\n";
    }

    Init(0.0, cfg.sim_days);

    // Aktivace denni bilance
    (new DailyBalanceEvent)->Activate(0.0);

    // Aktivace poruch kompresoru, odparovacu a cerpadel PZP
    if (cfg.enable_comp_failures) {
        for (auto& r : routes) {
            for (int u = 0; u < r.num_units; ++u) {
                (new UnitFailureProcess(r.units_store, cfg.comp_mtbf, cfg.comp_mttr))->Activate();
            }
        }
        for (int u = 0; u < cfg.pzp_pump_units; ++u) {
            (new UnitFailureProcess(pzp_pumps_store, cfg.comp_mtbf, cfg.comp_mttr))->Activate();
        }
    }

    // Aktivace nahodnych vypadku tras
    if (cfg.enable_random_outages) {
        for (auto& r : routes) {
            (new RandomRouteOutageProcess(r.id, cfg.route_mtbf, cfg.route_mttr))->Activate();
        }
    }

    // Aktivace scenarovych vypadku
    if (cfg.outage1_route >= 0 && cfg.outage1_duration > 0.0) {
        (new ScheduledOutageProcess(cfg.outage1_route, cfg.outage1_start, cfg.outage1_duration))->Activate();
    }
    if (cfg.outage2_route >= 0 && cfg.outage2_duration > 0.0) {
        (new ScheduledOutageProcess(cfg.outage2_route, cfg.outage2_start, cfg.outage2_duration))->Activate();
    }

    // Aktivace generatoru LNG tankeru (pokud existuje LNG trasa)
    for (auto& r : routes) {
        if (r.is_lng && r.max_capacity > 0.0) {
            // Planovany interval tak, aby prumerny dovoz mirne prevysoval regasifikaci (98 % vytizeni)
            double inter_arrival = cfg.lng_tanker_cargo / (r.max_capacity * 1.02);
            (new LNGTankerGenerator(inter_arrival, r.id))->Activate(Uniform(0.0, inter_arrival * 0.5));
            // Ostatni evropske lode sdilejici kotviste (cca 5/8 kapacity terminalu -> 1 lod za ~6 dni)
            (new BackgroundTankerGenerator(6.0))->Activate(Exponential(6.0));
        }
    }

    Run();

    if (trace_out.is_open()) {
        trace_out.close();
    }

    double min_pzp_pct = 100.0 * min_pzp_level / cfg.pzp_capacity;
    double end_pzp_pct = 100.0 * pzp_level / cfg.pzp_capacity;
    double avg_tanker_wait = (stat_tanker_wait.Number() > 0) ? stat_tanker_wait.MeanValue() : 0.0;
    double reliability_pct = (total_demand > 0.0) ? (100.0 * total_supplied / total_demand) : 100.0;

    if (cfg.summary_csv) {
        // Jednoradkovy CSV vystup pro automaticke zpracovani experimentu
        std::cout << std::fixed << std::setprecision(2)
                  << cfg.seed << ","
                  << total_demand << ","
                  << total_deficit << ","
                  << max_daily_deficit << ","
                  << deficit_days << ","
                  << volume_deficit_days << ","
                  << power_deficit_days << ","
                  << first_deficit_day << ","
                  << min_pzp_pct << ","
                  << end_pzp_pct << ","
                  << reliability_pct << ","
                  << tankers_arrived << ","
                  << avg_tanker_wait << ","
                  << lng_starvation_days << "\n";
    } else {
        std::cout << "=== Vysledky simulace zasobovani CR zemnim plynem ===\n";
        std::cout << std::fixed << std::setprecision(2);
        std::cout << "Celkova spotreba:          " << total_demand / 1000.0 << " TWh\n";
        std::cout << "Nepokryta poptavka:        " << total_deficit << " GWh ("
                  << (100.0 - reliability_pct) << " %)\n";
        std::cout << "Spolehlivost dodavek:      " << reliability_pct << " %\n";
        std::cout << "Pocet dnu s deficitem:     " << deficit_days
                  << " (objemovy: " << volume_deficit_days
                  << ", vykonovy: " << power_deficit_days << ")\n";
        std::cout << "Max. denni deficit:        " << max_daily_deficit << " GWh/d\n";
        std::cout << "Prvni den deficitu:        " << first_deficit_day << "\n";
        std::cout << "Min. napln PZP:            " << min_pzp_pct << " % ("
                  << min_pzp_level / 1000.0 << " TWh)\n";
        std::cout << "Konecna napln PZP:         " << end_pzp_pct << " %\n";
        std::cout << "LNG tankery / cekani:      " << tankers_arrived << " lodi, prumerne cekani "
                  << avg_tanker_wait << " dne, dny bez LNG v nadrzi: " << lng_starvation_days << "\n";
    }

    return 0;
}
