/**
 * IMS projekt T9: Preprava, uprava a skladovani ropy a zemniho plynu
 * Diskretni simulacni model zasobovani Ceske republiky zemnim plynem (SIMLIB/C++)
 *
 * Autori: Daniel Capka (xcapkad00), Miroslav Krystyn (xkrystm00)
 * Modelovy cas: 1.0 = 1 den (plynarensky rok = 365 dni, den 0 = 1. dubna)
 * Jednotky: GWh (objemy), GWh/den (toky a vykony), st. C (teplota)
 */

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include "simlib.h"

// Odmitaci metoda nad SIMLIB Normal() pro nezaporne / omezene veliciny
static double TruncatedNormalMin(double mean, double stddev, double min_val) {
    double val;
    do {
        val = Normal(mean, stddev);
    } while (val < min_val);
    return val;
}

static double TruncatedNormal(double mean, double stddev, double min_val, double max_val) {
    double val;
    do {
        val = Normal(mean, stddev);
    } while (val < min_val || val > max_val);
    return val;
}

struct SimConfig {
    long seed = 42;
    double sim_days = 365.0;
    int start_day_of_gas_year = 0; // 0 = 1. dubna, 183 = 1. rijna, 275 = 1. ledna

    // Podzemni zasobniky plynu CR (8 zasobniku soustavy CR bez D. Bojanovic, GIE AGSI+)
    double pzp_capacity = 38360.0;       // GWh (38.36 TWh)
    double pzp_init_fill = 0.35;         // relativni pocatecni napln (0..1)
    double pzp_init_gwh = -1.0;          // pokud >= 0, prepise pzp_capacity * pzp_init_fill
    double pzp_max_withdrawal = 638.1;   // GWh/d pri plnem tlaku
    double pzp_max_injection = 490.9;    // GWh/d
    int pzp_pump_units = 8;              // tezba + glykolove suseni plynu PZP
    bool pzp_pressure_curve = true;
    double pzp_curve_base = 0.20;        // W_max(f) = W_nom * (base + (1-base) * f^exp)
    double pzp_curve_exp = 0.50;         // odmocninova zavislost (PZP Uhrice: 79.6 vs 82.5 GWh/d pri 57 %)

    // Rezim "cz" = 3 dodavkove koridory CR (SZ potrubi, LNG, JV/J potrubi) + volitelny 4. koridor (PL)
    // Rezim "gates" = N nezavislych potrubnich bran se stejnou celkovou kapacitou
    std::string mode = "cz";
    double total_import_cap = 225.0;     // GWh/d celkova efektivni kapacita (v rezimu gates)
    int num_gates = 3;

    // Efektivne dostupne kapacity dodavkovych koridoru v rezimu "cz" [GWh/d]
    double cap_nw = 105.0;               // SZ potrubni koridor (norsky/zapadoevropsky plyn pres DE)
    double cap_lng = 75.0;               // LNG koridor (kvota CEZ)
    double cap_se = 45.0;                // JV/J potrubni koridor (SK/AT a alternativne Bavorsko)
    double cap_extra_gate = 0.0;         // volitelny 4. nezavisly koridor (PL / STORK II)

    // Parametry LNG terminalu
    bool lng_as_pipeline = false;        // nahrada LNG koridoru plynulym potrubim o stejne kapacite
    double lng_tank_capacity = 2500.0;   // GWh (pevninsky terminal ~2500 GWh; FSRU Eemshaven ~1280 GWh)
    double lng_tank_init_frac = 0.72;    // pocatecni napln vyrovnavaci nadrze (podil kapacity)
    double lng_tanker_cargo = 1050.0;    // GWh (~160 tis. m3 LNG)
    double lng_delay_mean = 2.5;         // prumerne zpozdeni tankeru na mori [dny]
    double lng_unload_mean = 1.25;       // doba pobytu/vykladky u kotviste [dny] (30 h)
    double lng_max_anchor_wait = 14.0;   // max. cekani tankeru na volne misto v nadrzi [dny]
    int lng_berths = 1;                  // sdilene kotviste
    int lng_vaporizers = 3;              // odparovaci jednotky (regasifikace)
    bool lng_shared_berth = true;        // sdileni kotviste s ostatnimi evropskymi odberateli (5/8)

    // Nahodne poruchy strojnych jednotek (kompresory, odparovace, tezba+suseni PZP)
    // MTBF=90 d, MTTR=2 d => provozni dostupnost ~97.8 %
    bool enable_comp_failures = true;
    double comp_mtbf = 90.0;
    double comp_mttr = 2.0;

    // Zatezove nahodne vypadky celych koridoru (krizovy stress-test)
    bool enable_random_outages = false;
    double route_mtbf = 180.0;
    double route_mttr = 14.0;

    // Planovane scenarove vypadky (index: 0 = SZ potrubi, 1 = LNG, 2 = JV/J, 3 = extra PL)
    int outage1_route = -1;
    double outage1_start = 0.0;
    double outage1_duration = 0.0;

    int outage2_route = -1;
    double outage2_start = 0.0;
    double outage2_duration = 0.0;

    // Extremni mrazova vlna
    double frost_start = -1.0;
    double frost_duration = 0.0;
    double frost_temp_delta = 0.0;

    // Vystup
    std::string trace_file = "";
    bool summary_csv = false;
    bool print_simlib_stats = false;
};

struct ImportRoute {
    int id;
    std::string name;
    bool is_lng;
    double max_capacity;          // GWh/den
    int num_units;                // pocet kompresorovych / odparovacich jednotek
    Store* units_store = nullptr;
    int active_outages = 0;       // citac soubeznych vypadku (zabrani predcasnemu ukonceni pri soubehu)
    double total_delivered = 0.0; // skutecne dodano do soustavy [GWh]

    bool is_down() const { return active_outages > 0; }
};

static SimConfig cfg;
static std::vector<ImportRoute> routes;

// Predgenerovana rada pocasi (Common Random Numbers nad SIMLIB RNG pro ferove srovnani scenaru)
static std::vector<double> weather_anomaly;
static std::vector<double> demand_noise_seq;

// Obsluzne zdroje SIMLIB
static Store* lng_berths_store = nullptr;
static Store* pzp_pumps_store = nullptr;

// Stavove veliciny
static double pzp_init_abs = 0.0;
static double pzp_level = 0.0;
static double lng_tank_init_abs = 0.0;
static double lng_tank_level = 0.0;
static double lng_reserved_space = 0.0;

// Statistiky SIMLIB
static Stat stat_pzp_fill_pct("Napln PZP [%]");
static Stat stat_daily_demand("Denni spotreba [GWh/d]");
static Stat stat_daily_deficit("Denni deficit [GWh/d]");
static Stat stat_tanker_berth_wait("Cekani LNG tankeru na kotviste [dny]");
static Stat stat_tanker_anchor_wait("Cekani LNG tankeru na misto v nadrzi [dny]");
static Stat stat_lng_tank_pct("Napln LNG nadrze [%]");

// Souhrnne citace a kontrola zachovani energie
static double total_demand = 0.0;
static double total_supplied = 0.0;
static double total_deficit = 0.0;
static double total_import_used = 0.0;
static double total_curtailed_gwh = 0.0;
static double max_daily_deficit = 0.0;
static int deficit_days = 0;
static int volume_deficit_days = 0;
static int power_deficit_days = 0;
static double min_pzp_level = 1e18;
static double max_pzp_level = 0.0;
static double first_deficit_day = -1.0;

static int tankers_arrived = 0;
static int tankers_unloaded = 0;
static int tankers_diverted = 0;
static double lng_unloaded_gwh = 0.0;
static double lng_drawn_gwh = 0.0;
static double lng_diverted_gwh = 0.0;
static double lng_starvation_days = 0.0;

static std::ofstream trace_out;

// Uzemni mesicni teplotni normaly CR 1991-2020 (CHMU), od dubna po brezen
static const double CHMU_NORMALS_FROM_APR[12] = {
    8.5, 13.1, 16.5, 18.3, 17.9, 13.0, 8.2, 3.5, -0.5, -1.4, -0.4, 3.2
};

// Stred mesice lezi v polovine intervalu (~den 15.2), cimz se odstrani 15denni fazovy posun
static double GetNormalTemperature(int gas_year_day) {
    int d = ((gas_year_day % 365) + 365) % 365;
    double shifted = std::fmod(d - 15.208333 + 365.0, 365.0);
    double month_pos = (shifted / 365.0) * 12.0;
    int m0 = static_cast<int>(std::floor(month_pos)) % 12;
    int m1 = (m0 + 1) % 12;
    double frac = month_pos - std::floor(month_pos);
    return CHMU_NORMALS_FROM_APR[m0] * (1.0 - frac) + CHMU_NORMALS_FROM_APR[m1] * frac;
}

// Kalibrace denni spotreby na data ERU (2024-2025): pri -9.6 st. C ~ 500.7 GWh/d
static double ComputeDailyDemand(double temp_c, double noise) {
    const double base_demand = 80.0;
    const double heating_deg = std::max(0.0, 15.0 - temp_c);
    const double expected = base_demand + heating_deg * 17.1;
    return expected * noise;
}

// Proces poruchy jedne strojni jednotky (kompresor, odparovac nebo linka tezby/suseni PZP)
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

// Nahodny vypadek celeho dodavkoveho koridoru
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
            routes[route_idx].active_outages++;
            Wait(Exponential(mttr));
            routes[route_idx].active_outages--;
        }
    }
};

// Planovany scenarovy vypadek koridoru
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
            routes[route_idx].active_outages++;
            Wait(dur_t);
            routes[route_idx].active_outages--;
        }
    }
};

// Proces LNG tankeru: namorni zpozdeni -> cekani na volne misto v nadrzi -> kotviste -> vykladka
class LNGTanker : public Process {
    double cargo;
    int lng_route_idx;
public:
    LNGTanker(double cargo_gwh, int r_idx) : cargo(cargo_gwh), lng_route_idx(r_idx) {}

    void Behavior() override {
        if (cfg.lng_delay_mean > 0.0) {
            Wait(Exponential(cfg.lng_delay_mean));
        }

        tankers_arrived++;
        const double anchor_start = Time;
        const double effective_cargo = std::min(cargo, cfg.lng_tank_capacity);

        // Cekani na rejde, pokud je terminal mimo provoz nebo nadrz nema misto pro cely naklad
        // (rezervace mista zabrani soubeznemu preplneni dvema tankery)
        while ((lng_route_idx >= 0 && routes[lng_route_idx].is_down()) ||
               (cfg.lng_tank_capacity - (lng_tank_level + lng_reserved_space) < effective_cargo - 1e-6)) {
            if (Time - anchor_start >= cfg.lng_max_anchor_wait) {
                stat_tanker_anchor_wait(Time - anchor_start);
                tankers_diverted++;
                lng_diverted_gwh += cargo;
                return;
            }
            Wait(0.25);
        }
        lng_reserved_space += effective_cargo;
        stat_tanker_anchor_wait(Time - anchor_start);

        // Fronta na sdilene kotviste terminalu
        const double berth_req_t = Time;
        Enter(*lng_berths_store, 1);
        stat_tanker_berth_wait(Time - berth_req_t);

        // Po uvolneni kotviste znovu overime, zda neni terminal odstaven
        if (lng_route_idx >= 0 && routes[lng_route_idx].is_down()) {
            lng_reserved_space -= effective_cargo;
            Leave(*lng_berths_store, 1);
            tankers_diverted++;
            lng_diverted_gwh += cargo;
            return;
        }

        // Plynula vykladka rozdelena do 4 kroku (prevence umeleho sucha behem 30h staceni)
        const double unload_time = TruncatedNormalMin(cfg.lng_unload_mean, 0.2, 0.5);
        const int steps = 4;
        const double step_dt = unload_time / steps;
        double remaining = cargo;
        double reserved_left = effective_cargo;

        for (int s = 0; s < steps; ++s) {
            Wait(step_dt);
            double chunk = cargo / steps;
            double free_space = std::max(0.0, cfg.lng_tank_capacity - lng_tank_level);
            double transferred = std::min({chunk, remaining, free_space});
            lng_tank_level += transferred;
            lng_unloaded_gwh += transferred;
            remaining -= transferred;
            double rel = std::min(reserved_left, chunk);
            lng_reserved_space -= rel;
            reserved_left -= rel;
        }
        if (reserved_left > 0.0) {
            lng_reserved_space -= reserved_left;
        }

        if (remaining > 1e-6) {
            lng_diverted_gwh += remaining;
        }
        tankers_unloaded++;

        Leave(*lng_berths_store, 1);
    }
};

// Ostatni evropske tankery sdilejici kotviste terminalu (5/8 kapacity terminalu)
class BackgroundLNGTanker : public Process {
    void Behavior() override {
        Enter(*lng_berths_store, 1);
        Wait(TruncatedNormalMin(cfg.lng_unload_mean, 0.2, 0.5));
        Leave(*lng_berths_store, 1);
    }
};

class BackgroundTankerGenerator : public Event {
    double mean_interval;
public:
    explicit BackgroundTankerGenerator(double inter) : mean_interval(inter) {}

    void Behavior() override {
        (new BackgroundLNGTanker)->Activate();
        Activate(Time + Exponential(mean_interval));
    }
};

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

// Denni bilancni udalost soustavy (krok = 1 den)
class DailyBalanceEvent : public Event {
    int day_counter = 0;

    void Behavior() override {
        const int gas_day = (cfg.start_day_of_gas_year + day_counter) % 365;
        const double norm_t = GetNormalTemperature(gas_day);
        double actual_temp = norm_t + weather_anomaly[day_counter];

        if (cfg.frost_start >= 0.0 && Time >= cfg.frost_start &&
            Time < cfg.frost_start + cfg.frost_duration) {
            actual_temp += cfg.frost_temp_delta;
        }

        const double demand = ComputeDailyDemand(actual_temp, demand_noise_seq[day_counter]);
        stat_daily_demand(demand);
        total_demand += demand;

        // 1. Maximalni dostupny pritok ze vsech koridoru (bez odecteni z LNG nadrze)
        double pipe_avail = 0.0;
        double lng_avail = 0.0;
        int lng_idx = -1;
        std::vector<double> route_cap(routes.size(), 0.0);

        for (size_t i = 0; i < routes.size(); ++i) {
            auto& r = routes[i];
            if (r.is_down()) {
                continue;
            }
            const double unit_ratio = static_cast<double>(r.units_store->Free()) /
                                      static_cast<double>(r.num_units);
            double avail = r.max_capacity * unit_ratio;

            if (r.is_lng) {
                lng_idx = static_cast<int>(i);
                if (lng_tank_level < avail - 1e-6) {
                    lng_starvation_days += 1.0;
                    avail = lng_tank_level;
                }
                lng_avail = avail;
            } else {
                pipe_avail += avail;
            }
            route_cap[i] = avail;
        }

        const double total_import_avail = pipe_avail + lng_avail;

        // 2. Kapacita PZP pro tento den
        const double pzp_pumps_ratio = static_cast<double>(pzp_pumps_store->Free()) /
                                       static_cast<double>(cfg.pzp_pump_units);
        const double fill_frac = (cfg.pzp_capacity > 0.0) ? (pzp_level / cfg.pzp_capacity) : 0.0;
        const double max_inj = cfg.pzp_max_injection * pzp_pumps_ratio;
        const double free_vol = std::max(0.0, cfg.pzp_capacity - pzp_level);
        const double max_absorbable = demand + std::min(max_inj, free_vol);

        // 3. Skutecne odebrany dovoz: pri prebytku nad volny objem PZP se omezi odber,
        //    aby se zbytecne nevycerpavala LNG nadrz
        double actual_import = std::min(total_import_avail, max_absorbable);
        double surplus_curtailed = total_import_avail - actual_import;
        total_curtailed_gwh += surplus_curtailed;

        double lng_used = lng_avail;
        double pipe_used = pipe_avail;
        if (surplus_curtailed > 0.0) {
            double cut_lng = std::min(lng_used, surplus_curtailed);
            lng_used -= cut_lng;
            double cut_pipe = surplus_curtailed - cut_lng;
            pipe_used -= cut_pipe;
        }

        if (lng_idx >= 0) {
            lng_tank_level -= lng_used;
            lng_drawn_gwh += lng_used;
            routes[lng_idx].total_delivered += lng_used;
            stat_lng_tank_pct(100.0 * lng_tank_level / cfg.lng_tank_capacity);
        }
        if (pipe_avail > 0.0) {
            const double scale = pipe_used / pipe_avail;
            for (size_t i = 0; i < routes.size(); ++i) {
                if (!routes[i].is_lng) {
                    routes[i].total_delivered += route_cap[i] * scale;
                }
            }
        }
        total_import_used += actual_import;

        // 4. Bilance s PZP (vtlaceni / vytlaceni)
        const double balance = actual_import - demand;
        double pzp_flow = 0.0;
        double deficit = 0.0;

        if (balance >= 0.0) {
            pzp_level += balance;
            pzp_flow = balance;
            total_supplied += demand;
        } else {
            const double needed = -balance;
            double pressure_factor = 1.0;
            if (cfg.pzp_pressure_curve) {
                pressure_factor = cfg.pzp_curve_base +
                    (1.0 - cfg.pzp_curve_base) * std::pow(std::max(0.0, fill_frac), cfg.pzp_curve_exp);
            }
            const double max_withd = cfg.pzp_max_withdrawal * pzp_pumps_ratio * pressure_factor;
            const double withdrawn = std::min({needed, max_withd, pzp_level});

            pzp_level -= withdrawn;
            pzp_flow = -withdrawn;

            deficit = needed - withdrawn;
            total_supplied += (demand - deficit);

            if (deficit > 1e-6) {
                deficit_days++;
                total_deficit += deficit;
                if (deficit > max_daily_deficit) max_daily_deficit = deficit;
                if (first_deficit_day < 0.0) first_deficit_day = Time;

                if (pzp_level <= 0.01 * cfg.pzp_capacity) {
                    volume_deficit_days++;
                } else {
                    power_deficit_days++;
                }
            }
        }

        // 5. Zaznam statistik
        if (pzp_level < min_pzp_level) min_pzp_level = pzp_level;
        if (pzp_level > max_pzp_level) max_pzp_level = pzp_level;
        stat_pzp_fill_pct(100.0 * pzp_level / cfg.pzp_capacity);
        stat_daily_deficit(deficit);

        if (trace_out.is_open()) {
            trace_out << day_counter << ","
                      << gas_day << ","
                      << std::fixed << std::setprecision(2)
                      << actual_temp << ","
                      << demand << ","
                      << total_import_avail << ","
                      << actual_import << ","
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

static void PrintUsage(const char* prog) {
    std::cout << "Pouziti: " << prog << " [prepinace]\n"
              << "  --seed <N>                pocatecni seed SIMLIB (vychozi 42)\n"
              << "  --days <D>                delka simulace ve dnech (vychozi 365)\n"
              << "  --start-day <D>           pocatecni den roku (0=1.4., 183=1.10., 275=1.1.)\n"
              << "  --mode <cz|gates>         rezim vstupnich koridoru\n"
              << "  --cap-nw <GWh/d>          kapacita SZ potrubniho koridoru (vychozi 105)\n"
              << "  --cap-lng <GWh/d>         kapacita LNG koridoru (vychozi 75)\n"
              << "  --cap-se <GWh/d>          kapacita JV/J potrubniho koridoru (vychozi 45)\n"
              << "  --extra-gate <GWh/d>      kapacita 4. koridoru PL (vychozi 0)\n"
              << "  --num-gates <N>           pocet bran v rezimu gates (vychozi 3)\n"
              << "  --total-cap <GWh/d>       celkova kapacita v rezimu gates (vychozi 225)\n"
              << "  --pzp-cap <GWh>           pracovni objem PZP (vychozi 38360)\n"
              << "  --pzp-init <0..1>         pocatecni napln PZP podilem (vychozi 0.35)\n"
              << "  --pzp-init-gwh <GWh>      absolutni pocatecni napln PZP (prepise --pzp-init)\n"
              << "  --pzp-withd <GWh/d>       max. vykon vytlaceni PZP (vychozi 638.1)\n"
              << "  --pzp-inj <GWh/d>         max. vykon vtlaceni PZP (vychozi 490.9)\n"
              << "  --pzp-curve <base> <exp>  parametry tlakove krivky (vychozi 0.20 0.50)\n"
              << "  --no-pressure-curve       vypne pokles vykonu s tlakem\n"
              << "  --lng-as-pipeline         nahradi LNG koridor plynulym potrubim\n"
              << "  --lng-delay <dny>         prumerne zpozdeni tankeru (vychozi 2.5)\n"
              << "  --lng-tank <GWh>          kapacita LNG nadrze (vychozi 2500)\n"
              << "  --lng-cargo <GWh>         velikost nakladu tankeru (vychozi 1050)\n"
              << "  --no-comp-fail            vypne poruchy strojnych jednotek\n"
              << "  --random-outages          zapne nahodne vypadky celych koridoru\n"
              << "  --route-mtbf <dny>        MTBF koridoru (vychozi 180)\n"
              << "  --route-mttr <dny>        MTTR koridoru (vychozi 14)\n"
              << "  --outage1 <r> <t0> <dur>  planovany vypadek 1\n"
              << "  --outage2 <r> <t0> <dur>  planovany vypadek 2\n"
              << "  --frost <t0> <dur> <dT>   extremni mrazova vlna (dT < 0)\n"
              << "  --trace <soubor.csv>      ulozi denni prubeh\n"
              << "  --csv                     jednoradkovy CSV vystup\n"
              << "  --simlib-stats            vypise tabulky SIMLIB Stat\n";
}

static void ParseArgs(int argc, char* argv[]) {
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto need_val = [&](const std::string& flag) -> std::string {
            if (i + 1 >= argc) {
                throw std::runtime_error("Chybi hodnota pro prepinac " + flag);
            }
            return argv[++i];
        };

        if (arg == "--help" || arg == "-h") {
            PrintUsage(argv[0]);
            std::exit(0);
        }
        else if (arg == "--seed") cfg.seed = std::stol(need_val(arg));
        else if (arg == "--days") cfg.sim_days = std::stod(need_val(arg));
        else if (arg == "--start-day") cfg.start_day_of_gas_year = std::stoi(need_val(arg));
        else if (arg == "--mode") cfg.mode = need_val(arg);
        else if (arg == "--cap-nw") cfg.cap_nw = std::stod(need_val(arg));
        else if (arg == "--cap-lng") cfg.cap_lng = std::stod(need_val(arg));
        else if (arg == "--cap-se") cfg.cap_se = std::stod(need_val(arg));
        else if (arg == "--extra-gate") cfg.cap_extra_gate = std::stod(need_val(arg));
        else if (arg == "--num-gates") cfg.num_gates = std::stoi(need_val(arg));
        else if (arg == "--total-cap") cfg.total_import_cap = std::stod(need_val(arg));
        else if (arg == "--pzp-cap") cfg.pzp_capacity = std::stod(need_val(arg));
        else if (arg == "--pzp-init") cfg.pzp_init_fill = std::stod(need_val(arg));
        else if (arg == "--pzp-init-gwh") cfg.pzp_init_gwh = std::stod(need_val(arg));
        else if (arg == "--pzp-withd") cfg.pzp_max_withdrawal = std::stod(need_val(arg));
        else if (arg == "--pzp-inj") cfg.pzp_max_injection = std::stod(need_val(arg));
        else if (arg == "--pzp-curve") {
            cfg.pzp_curve_base = std::stod(need_val(arg));
            cfg.pzp_curve_exp = std::stod(need_val(arg));
        }
        else if (arg == "--no-pressure-curve") cfg.pzp_pressure_curve = false;
        else if (arg == "--lng-as-pipeline") cfg.lng_as_pipeline = true;
        else if (arg == "--lng-delay") cfg.lng_delay_mean = std::stod(need_val(arg));
        else if (arg == "--lng-tank") cfg.lng_tank_capacity = std::stod(need_val(arg));
        else if (arg == "--lng-cargo") cfg.lng_tanker_cargo = std::stod(need_val(arg));
        else if (arg == "--no-shared-berth") cfg.lng_shared_berth = false;
        else if (arg == "--no-comp-fail") cfg.enable_comp_failures = false;
        else if (arg == "--random-outages") cfg.enable_random_outages = true;
        else if (arg == "--route-mtbf") cfg.route_mtbf = std::stod(need_val(arg));
        else if (arg == "--route-mttr") cfg.route_mttr = std::stod(need_val(arg));
        else if (arg == "--outage1") {
            cfg.outage1_route = std::stoi(need_val(arg));
            cfg.outage1_start = std::stod(need_val(arg));
            cfg.outage1_duration = std::stod(need_val(arg));
        }
        else if (arg == "--outage2") {
            cfg.outage2_route = std::stoi(need_val(arg));
            cfg.outage2_start = std::stod(need_val(arg));
            cfg.outage2_duration = std::stod(need_val(arg));
        }
        else if (arg == "--frost") {
            cfg.frost_start = std::stod(need_val(arg));
            cfg.frost_duration = std::stod(need_val(arg));
            cfg.frost_temp_delta = std::stod(need_val(arg));
        }
        else if (arg == "--trace") cfg.trace_file = need_val(arg);
        else if (arg == "--csv") cfg.summary_csv = true;
        else if (arg == "--simlib-stats") cfg.print_simlib_stats = true;
        else {
            throw std::runtime_error("Neznamy prepinac: " + arg);
        }
    }

    if (cfg.mode != "cz" && cfg.mode != "gates") {
        throw std::runtime_error("Neplatny rezim --mode (povoleno: cz, gates)");
    }
    if (cfg.sim_days <= 0.0 || cfg.pzp_capacity <= 0.0 || cfg.num_gates <= 0) {
        throw std::runtime_error("Delka simulace, kapacita PZP a pocet bran musi byt kladne");
    }
}

int main(int argc, char* argv[]) {
    try {
        ParseArgs(argc, argv);
    } catch (const std::exception& e) {
        std::cerr << "Chyba argumentu: " << e.what() << "\n";
        return 1;
    }

    RandomSeed(cfg.seed);

    // Predgenerovani denni teplotni odchylky AR(1) a sumu spotreby (CRN pres SIMLIB RNG)
    // Stacionarni rozptyl AR(1): sigma_stat = sigma_eps / sqrt(1 - phi^2)
    const int n_days = static_cast<int>(std::ceil(cfg.sim_days)) + 2;
    const double ar_phi = 0.75;
    const double ar_sigma = 2.3;
    const double stat_sigma = ar_sigma / std::sqrt(1.0 - ar_phi * ar_phi);

    weather_anomaly.resize(n_days);
    demand_noise_seq.resize(n_days);
    double cur_anom = Normal(0.0, stat_sigma);
    for (int d = 0; d < n_days; ++d) {
        cur_anom = ar_phi * cur_anom + Normal(0.0, ar_sigma);
        weather_anomaly[d] = cur_anom;
        demand_noise_seq[d] = TruncatedNormal(1.0, 0.03, 0.85, 1.15);
    }

    // Pocatecni stavy zasobniku
    if (cfg.pzp_init_gwh >= 0.0) {
        pzp_init_abs = std::min(cfg.pzp_init_gwh, cfg.pzp_capacity);
    } else {
        pzp_init_abs = cfg.pzp_capacity * std::clamp(cfg.pzp_init_fill, 0.0, 1.0);
    }
    pzp_level = pzp_init_abs;
    min_pzp_level = pzp_level;
    max_pzp_level = pzp_level;

    lng_tank_init_abs = cfg.lng_tank_capacity * std::clamp(cfg.lng_tank_init_frac, 0.0, 1.0);
    lng_tank_level = lng_tank_init_abs;

    lng_berths_store = new Store("LNG_Kotviste", cfg.lng_berths);
    pzp_pumps_store = new Store("PZP_Tezba_Suseni", cfg.pzp_pump_units);

    if (cfg.mode == "cz") {
        routes.push_back({0, "Koridor_SZ_Potrubi", false, cfg.cap_nw, 4, nullptr, 0, 0.0});
        routes.push_back({1, cfg.lng_as_pipeline ? "Koridor_LNG_jako_Potrubi" : "Koridor_LNG",
                          !cfg.lng_as_pipeline, cfg.cap_lng, cfg.lng_vaporizers, nullptr, 0, 0.0});
        routes.push_back({2, "Koridor_JV_J", false, cfg.cap_se, 3, nullptr, 0, 0.0});
        if (cfg.cap_extra_gate > 0.0) {
            routes.push_back({3, "Koridor_PL_Novy", false, cfg.cap_extra_gate, 3, nullptr, 0, 0.0});
        }
    } else {
        const double per_gate = cfg.total_import_cap / static_cast<double>(cfg.num_gates);
        for (int g = 0; g < cfg.num_gates; ++g) {
            routes.push_back({g, "Brana_" + std::to_string(g), false, per_gate, 3, nullptr, 0, 0.0});
        }
    }

    for (auto& r : routes) {
        std::string st_name = "Jednotky_" + r.name;
        r.units_store = new Store(st_name.c_str(), r.num_units);
    }

    if (!cfg.trace_file.empty()) {
        trace_out.open(cfg.trace_file);
        if (!trace_out.is_open()) {
            std::cerr << "Nelze otevrit soubor pro zapis: " << cfg.trace_file << "\n";
            return 1;
        }
        trace_out << "day,gas_day,temp_c,demand_gwh,import_avail_gwh,import_used_gwh,"
                  << "pzp_flow_gwh,pzp_level_gwh,pzp_pct,lng_tank_gwh,deficit_gwh\n";
    }

    Init(0.0, cfg.sim_days);

    (new DailyBalanceEvent)->Activate(0.0);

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

    if (cfg.enable_random_outages) {
        for (auto& r : routes) {
            (new RandomRouteOutageProcess(r.id, cfg.route_mtbf, cfg.route_mttr))->Activate();
        }
    }

    if (cfg.outage1_route >= 0 && cfg.outage1_duration > 0.0) {
        (new ScheduledOutageProcess(cfg.outage1_route, cfg.outage1_start, cfg.outage1_duration))->Activate();
    }
    if (cfg.outage2_route >= 0 && cfg.outage2_duration > 0.0) {
        (new ScheduledOutageProcess(cfg.outage2_route, cfg.outage2_start, cfg.outage2_duration))->Activate();
    }

    for (auto& r : routes) {
        if (r.is_lng && r.max_capacity > 0.0) {
            // Planovany prumer dodavek mirne nad jmenovitou regasifikaci (+2 %)
            const double inter_arrival = cfg.lng_tanker_cargo / (r.max_capacity * 1.02);
            (new LNGTankerGenerator(inter_arrival, r.id))->Activate(Uniform(0.0, inter_arrival * 0.5));
            if (cfg.lng_shared_berth) {
                // Ostatni uzivatele sdileji 5/8 kapacity terminalu oproti 3/8 pro CR
                const double bg_interval = inter_arrival * (3.0 / 5.0);
                (new BackgroundTankerGenerator(bg_interval))->Activate(Exponential(bg_interval));
            }
        }
    }

    Run();

    if (trace_out.is_open()) {
        trace_out.close();
    }

    // Overeni zakona zachovani energie v PZP, LNG nadrzi i na souctu koridoru
    double sum_routes = 0.0;
    for (const auto& r : routes) {
        sum_routes += r.total_delivered;
    }
    const double pzp_bal_err = std::fabs((pzp_init_abs + total_import_used) - (pzp_level + total_supplied));
    const double lng_bal_err = std::fabs((lng_tank_init_abs + lng_unloaded_gwh) - (lng_tank_level + lng_drawn_gwh));
    const double route_bal_err = std::fabs(sum_routes - total_import_used);
    const double max_bal_err = std::max({pzp_bal_err, lng_bal_err, route_bal_err});

    const double min_pzp_pct = 100.0 * min_pzp_level / cfg.pzp_capacity;
    const double max_pzp_pct = 100.0 * max_pzp_level / cfg.pzp_capacity;
    const double end_pzp_pct = 100.0 * pzp_level / cfg.pzp_capacity;
    const double avg_berth_wait = (stat_tanker_berth_wait.Number() > 0) ? stat_tanker_berth_wait.MeanValue() : 0.0;
    const double avg_anchor_wait = (stat_tanker_anchor_wait.Number() > 0) ? stat_tanker_anchor_wait.MeanValue() : 0.0;
    const double reliability_pct = (total_demand > 0.0) ? (100.0 * total_supplied / total_demand) : 100.0;

    if (cfg.summary_csv) {
        std::cout << std::fixed << std::setprecision(4)
                  << cfg.seed << ","
                  << total_demand << ","
                  << total_deficit << ","
                  << max_daily_deficit << ","
                  << deficit_days << ","
                  << volume_deficit_days << ","
                  << power_deficit_days << ","
                  << first_deficit_day << ","
                  << min_pzp_pct << ","
                  << max_pzp_pct << ","
                  << end_pzp_pct << ","
                  << reliability_pct << ","
                  << tankers_arrived << ","
                  << tankers_diverted << ","
                  << avg_berth_wait << ","
                  << avg_anchor_wait << ","
                  << lng_starvation_days << ","
                  << lng_diverted_gwh << ","
                  << max_bal_err << "\n";
    } else {
        std::cout << "=== Vysledky simulace zasobovani CR zemnim plynem ===\n";
        std::cout << std::fixed << std::setprecision(2);
        std::cout << "Celkova spotreba:          " << total_demand / 1000.0 << " TWh\n";
        std::cout << "Prumerna denni spotreba:   " << stat_daily_demand.MeanValue() << " GWh/d\n";
        std::cout << "Vyuzity dovoz / omezeni:   " << total_import_used / 1000.0 << " TWh"
                  << " (omezeno pri plnem PZP: " << total_curtailed_gwh << " GWh)\n";
        std::cout << "Nepokryta poptavka:        " << total_deficit << " GWh ("
                  << (100.0 - reliability_pct) << " %)\n";
        std::cout << "Spolehlivost dodavek:      " << reliability_pct << " %\n";
        std::cout << "Dny s deficitem:           " << deficit_days
                  << " (objemovy: " << volume_deficit_days
                  << ", vykonovy: " << power_deficit_days << ")\n";
        std::cout << "Max. denni deficit:        " << max_daily_deficit << " GWh/d\n";
        std::cout << "Prvni den deficitu:        " << first_deficit_day << "\n";
        std::cout << "PZP min / max / konec:     " << min_pzp_pct << " % / "
                  << max_pzp_pct << " % / " << end_pzp_pct << " % (prumer "
                  << stat_pzp_fill_pct.MeanValue() << " %)\n";
        for (const auto& r : routes) {
            std::cout << "  - " << std::left << std::setw(26) << r.name
                      << std::right << std::setw(6) << r.total_delivered / 1000.0 << " TWh\n";
        }
        std::cout << "LNG tankery:               " << tankers_arrived << " priplulo, "
                  << tankers_unloaded << " vylozeno, " << tankers_diverted << " presmerovano ("
                  << lng_diverted_gwh << " GWh)\n";
        std::cout << "LNG cekani (kotv. / nadrz):" << " " << avg_berth_wait << " d / "
                  << avg_anchor_wait << " d, dny s nedostatkem LNG: " << lng_starvation_days << "\n";
        if (stat_lng_tank_pct.Number() > 0) {
            std::cout << "LNG prumerna napln nadrze: " << stat_lng_tank_pct.MeanValue() << " %\n";
        }
        std::cout << "Max. chyba bilance:        " << std::scientific << max_bal_err << " GWh\n";

        if (cfg.print_simlib_stats) {
            stat_daily_demand.Output();
            stat_daily_deficit.Output();
            stat_pzp_fill_pct.Output();
            stat_tanker_berth_wait.Output();
            stat_tanker_anchor_wait.Output();
            stat_lng_tank_pct.Output();
        }
    }

    for (auto& r : routes) {
        delete r.units_store;
    }
    delete lng_berths_store;
    delete pzp_pumps_store;

    return 0;
}
