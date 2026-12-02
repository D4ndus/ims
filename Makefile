CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra
LDFLAGS = -lsimlib -lm

TARGET = gas_sim
SRC = src/model.cpp

all: $(TARGET)

$(TARGET): $(SRC)
	$(CXX) $(CXXFLAGS) -o $@ $< $(LDFLAGS)

run: $(TARGET)
	./$(TARGET) --trace results/baseline_trace.csv

experiments: $(TARGET)
	python3 scripts/run_experiments.py

clean:
	rm -f $(TARGET) results/*.csv results/plots/*.png
