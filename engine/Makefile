CXX = g++
CXXFLAGS = -O2 -std=c++17 -Wall -Wextra

engine: engine.cpp motor.hpp
	$(CXX) $(CXXFLAGS) -o engine engine.cpp

clean:
	rm -f engine experimentos

experimentos: experimentos.cpp motor.hpp
	$(CXX) $(CXXFLAGS) -o experimentos experimentos.cpp
