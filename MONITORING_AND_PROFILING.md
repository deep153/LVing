# Monitoring & Profiling Guide

## Overview
This guide provides commands and queries to monitor, profile, and validate the performance optimizations for the `/convert` endpoint.

---

## Pre-Optimization Baseline Measurement

### 1. Create Test Files

```bash
# Small test file (100 lines)
cat > small.rs <<'EOF'
fn factorial(n: u32) -> u32 {
    match n {
        0 => 1,
        _ => n * factorial(n - 1),
    }
}

fn fibonacci(n: u32) -> u32 {
    match n {
        0 => 0,
        1 => 1,
        _ => fibonacci(n - 1) + fibonacci(n - 2),
    }
}

fn is_prime(n: u32) -> bool {
    if n < 2 { return false; }
    for i in 2..n {
        if n % i == 0 { return false; }
    }
    true
}

struct Point { x: f64, y: f64 }

impl Point {
    fn new(x: f64, y: f64) -> Self {
        Point { x, y }
    }
    
    fn distance(&self, other: &Point) -> f64 {
        let dx = self.x - other.x;
        let dy = self.y - other.y;
        (dx * dx + dy * dy).sqrt()
    }
}

fn main() {
    println!("Factorial of 10: {}", factorial(10));
    println!("Fibonacci of 15: {}", fibonacci(15));
    
    for i in 1..20 {
        if is_prime(i) {
            println!("{} is prime", i);
        }
    }
    
    let p1 = Point::new(0.0, 0.0);
    let p2 = Point::new(3.0, 4.0);
    println!("Distance: {}", p1.distance(&p2));
}
EOF

# Medium test file (generate more code)
cat > medium.rs <<'EOF'
// Binary tree implementation
#[derive(Debug)]
struct Node {
    value: i32,
    left: Option<Box<Node>>,
    right: Option<Box<Node>>,
}

impl Node {
    fn new(value: i32) -> Self {
        Node { value, left: None, right: None }
    }
    
    fn insert(&mut self, value: i32) {
        if value < self.value {
            match self.left {
                Some(ref mut left) => left.insert(value),
                None => self.left = Some(Box::new(Node::new(value))),
            }
        } else {
            match self.right {
                Some(ref mut right) => right.insert(value),
                None => self.right = Some(Box::new(Node::new(value))),
            }
        }
    }
    
    fn search(&self, value: i32) -> bool {
        if value == self.value {
            return true;
        } else if value < self.value {
            match self.left {
                Some(ref left) => left.search(value),
                None => false,
            }
        } else {
            match self.right {
                Some(ref right) => right.search(value),
                None => false,
            }
        }
    }
    
    fn inorder(&self) {
        if let Some(ref left) = self.left {
            left.inorder();
        }
        println!("{}", self.value);
        if let Some(ref right) = self.right {
            right.inorder();
        }
    }
}

// Sorting algorithms
fn bubble_sort(arr: &mut [i32]) {
    let n = arr.len();
    for i in 0..n {
        for j in 0..n - i - 1 {
            if arr[j] > arr[j + 1] {
                arr.swap(j, j + 1);
            }
        }
    }
}

fn quick_sort(arr: &mut [i32]) {
    if arr.len() <= 1 {
        return;
    }
    let pivot = arr.len() / 2;
    arr.swap(pivot, arr.len() - 1);
    let mut i = 0;
    for j in 0..arr.len() - 1 {
        if arr[j] < arr[arr.len() - 1] {
            arr.swap(i, j);
            i += 1;
        }
    }
    arr.swap(i, arr.len() - 1);
    quick_sort(&mut arr[0..i]);
    quick_sort(&mut arr[i + 1..]);
}

// Hash map implementation
struct HashMap {
    buckets: Vec<Vec<(String, i32)>>,
}

impl HashMap {
    fn new(capacity: usize) -> Self {
        HashMap {
            buckets: vec![Vec::new(); capacity],
        }
    }
    
    fn hash(&self, key: &str) -> usize {
        key.chars().fold(0, |acc, c| acc + c as usize) % self.buckets.len()
    }
    
    fn insert(&mut self, key: String, value: i32) {
        let index = self.hash(&key);
        self.buckets[index].push((key, value));
    }
    
    fn get(&self, key: &str) -> Option<i32> {
        let index = self.hash(key);
        for (k, v) in &self.buckets[index] {
            if k == key {
                return Some(*v);
            }
        }
        None
    }
}

fn main() {
    // Test binary tree
    let mut root = Node::new(50);
    for i in vec![30, 70, 20, 40, 60, 80] {
        root.insert(i);
    }
    println!("Inorder traversal:");
    root.inorder();
    println!("Search 40: {}", root.search(40));
    
    // Test sorting
    let mut arr = vec![64, 34, 25, 12, 22, 11, 90];
    bubble_sort(&mut arr);
    println!("Bubble sorted: {:?}", arr);
    
    let mut arr2 = vec![64, 34, 25, 12, 22, 11, 90];
    quick_sort(&mut arr2);
    println!("Quick sorted: {:?}", arr2);
    
    // Test hash map
    let mut map = HashMap::new(10);
    map.insert("one".to_string(), 1);
    map.insert("two".to_string(), 2);
    println!("Get 'one': {:?}", map.get("one"));
}
EOF
```

---

### 2. Baseline Performance Test

```bash
#!/bin/bash
# baseline_test.sh

echo "=========================================="
echo "BASELINE PERFORMANCE TEST"
echo "Date: $(date)"
echo "=========================================="
echo

# Function to test conversion
test_conversion() {
    local file=$1
    local name=$2
    
    echo "=== Testing: $name ($file) ==="
    
    # Clear Neo4j database before test
    echo "Clearing Neo4j database..."
    docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH (n) DETACH DELETE n;" 2>/dev/null || echo "Neo4j clear failed (OK if first run)"
    
    # Measure conversion time
    echo "Starting conversion..."
    START=$(date +%s.%N)
    RESPONSE=$(curl -s -X POST -F "code=@$file" http://localhost:8000/convert/)
    END=$(date +%s.%N)
    
    # Calculate duration
    DURATION=$(echo "$END - $START" | bc)
    
    # Extract return code
    RETURN_CODE=$(echo "$RESPONSE" | jq -r '.return_code')
    
    echo "Duration: ${DURATION}s"
    echo "Return code: $RETURN_CODE"
    
    # Count nodes and edges in Neo4j
    echo "Counting graph elements..."
    NODE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH (n) RETURN count(n) AS count;" --format plain 2>/dev/null | tail -1)
    EDGE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH ()-[r]->() RETURN count(r) AS count;" --format plain 2>/dev/null | tail -1)
    
    echo "Nodes created: $NODE_COUNT"
    echo "Edges created: $EDGE_COUNT"
    echo
    
    # Record to CSV
    echo "$name,$file,$DURATION,$NODE_COUNT,$EDGE_COUNT,$RETURN_CODE" >> baseline_results.csv
}

# Initialize results file
echo "Test,File,Duration(s),Nodes,Edges,ReturnCode" > baseline_results.csv

# Run tests
test_conversion "small.rs" "Small"
sleep 5
test_conversion "medium.rs" "Medium"

echo "=========================================="
echo "BASELINE TEST COMPLETE"
echo "Results saved to: baseline_results.csv"
echo "=========================================="
```

---

### 3. Docker Resource Monitoring

```bash
#!/bin/bash
# monitor_resources.sh

echo "Monitoring Docker resource usage during conversion..."
echo "Press Ctrl+C to stop"
echo

# Create header
echo "Timestamp,Container,CPU%,Memory,MemLimit,MemPercent,NetIO,BlockIO" > resource_usage.csv

# Monitor loop
while true; do
    TIMESTAMP=$(date +%s)
    docker stats --no-stream --format "{{.Container}},{{.CPUPerc}},{{.MemUsage}},{{.MemPerc}},{{.NetIO}},{{.BlockIO}}" | \
        while IFS= read -r line; do
            echo "$TIMESTAMP,$line" >> resource_usage.csv
        done
    sleep 2
done
```

Run this in a separate terminal during conversions:
```bash
chmod +x monitor_resources.sh
./monitor_resources.sh &
MONITOR_PID=$!

# Run your tests
./baseline_test.sh

# Stop monitoring
kill $MONITOR_PID
```

---

## Neo4j Profiling Queries

### Connect to Neo4j Browser
```
URL: http://localhost:7474
User: neo4j
Password: [from your .env file]
```

### Query 1: Graph Statistics

```cypher
// Count all nodes by label
MATCH (n)
RETURN labels(n) AS label, count(n) AS count
ORDER BY count DESC;

// Count all relationships by type
MATCH ()-[r]->()
RETURN type(r) AS type, count(r) AS count
ORDER BY count DESC;

// Total graph size
MATCH (n)
WITH count(n) AS nodeCount
MATCH ()-[r]->()
RETURN nodeCount, count(r) AS edgeCount;
```

### Query 2: Memory Usage

```cypher
// Database memory statistics
CALL apoc.monitor.kernel() YIELD data
RETURN data;

// Store file sizes
CALL apoc.monitor.store() YIELD data
RETURN data;

// Transaction statistics
CALL dbms.queryJmx('org.neo4j:name=Transactions,*') 
YIELD attributes
RETURN attributes;
```

### Query 3: Index Usage

```cypher
// List all indexes
CALL db.indexes()
YIELD name, state, populationPercent, type, labelsOrTypes, properties
RETURN *;

// Show index statistics
CALL apoc.schema.nodes() YIELD label, properties, unique
RETURN *;
```

### Query 4: Query Performance Profiling

```cypher
// Profile a simple match query
PROFILE MATCH (n) RETURN count(n);

// Profile relationship query
PROFILE MATCH (n)-[r]->(m) 
RETURN type(r), count(r);

// Explain query plan (without execution)
EXPLAIN MATCH (n:Node)-[:EDGE]->(m:Node)
WHERE n.id = 'some_id'
RETURN m;
```

---

## CPG Processing Analysis

### 1. Enable Detailed Logging

Add to `docker-compose.yml` backend environment:
```yaml
environment:
  - LOG_LEVEL=DEBUG
  - CPG_LOG_LEVEL=DEBUG
  - RUST_LOG=debug
```

### 2. Analyze LLVM-IR File Size

```bash
#!/bin/bash
# analyze_llvm_size.sh

echo "Analyzing LLVM-IR file size..."

# Test file
TEST_FILE="small.rs"

# Compile with current settings
rustc --emit=llvm-ir -g -C debuginfo=2 -C opt-level=0 -o current.ll "$TEST_FILE"

# Compile with optimized settings
rustc --emit=llvm-ir -C debuginfo=1 -C opt-level=1 -o optimized.ll "$TEST_FILE"

# Compare sizes
echo "=== File Size Comparison ==="
echo "Current flags:"
ls -lh current.ll | awk '{print "  Size: " $5 " (" $5 " bytes)"}'
wc -l current.ll | awk '{print "  Lines: " $1}'

echo ""
echo "Optimized flags:"
ls -lh optimized.ll | awk '{print "  Size: " $5 " (" $5 " bytes)"}'
wc -l optimized.ll | awk '{print "  Lines: " $1}'

# Calculate reduction
CURRENT_LINES=$(wc -l < current.ll)
OPT_LINES=$(wc -l < optimized.ll)
REDUCTION=$(echo "scale=2; 100 * (1 - $OPT_LINES / $CURRENT_LINES)" | bc)

echo ""
echo "Reduction: ${REDUCTION}%"

# Show content preview
echo ""
echo "=== Content Preview (first 20 lines) ==="
echo "Current:"
head -20 current.ll | sed 's/^/  /'
echo ""
echo "Optimized:"
head -20 optimized.ll | sed 's/^/  /'

# Cleanup
rm current.ll optimized.ll
```

---

## Java JVM Profiling

### 1. Enable JVM Logging

Add to `docker-compose.yml` backend JAVA_OPTS:
```yaml
- JAVA_OPTS=-Xmx3g -Xms2g -XX:+UseG1GC -XX:+PrintGCDetails -XX:+PrintGCDateStamps -Xloggc:/app/gc.log
```

### 2. Analyze GC Logs

```bash
# Inside backend container
docker exec -it $(docker-compose ps -q backend) bash

# View GC log
tail -f /app/gc.log

# Analyze GC statistics
grep "Full GC" /app/gc.log | wc -l  # Count full GC events
grep "GC pause" /app/gc.log | awk '{print $NF}' | sort -n  # GC pause times
```

### 3. JVM Memory Analysis

```bash
# Get JVM memory info during processing
docker exec $(docker-compose ps -q backend) sh -c '
  jps -l | grep cpg | awk "{print \$1}" | xargs jstat -gcutil -t -h10 1000
'
```

---

## Network Analysis

### 1. Neo4j Bolt Traffic Monitoring

```bash
# Monitor Bolt protocol traffic (port 7687)
docker exec $(docker-compose ps -q neo4j) tcpdump -i any -n port 7687 -w /tmp/bolt_traffic.pcap

# Analyze packet count
docker exec $(docker-compose ps -q neo4j) tcpdump -r /tmp/bolt_traffic.pcap | wc -l
```

### 2. Transaction Rate Monitoring

```cypher
// In Neo4j browser, monitor live transactions
CALL dbms.listTransactions() 
YIELD transactionId, currentQuery, elapsedTime, status
RETURN *;

// Monitor transaction metrics
CALL dbms.queryJmx('org.neo4j:name=Transactions,*') 
YIELD attributes
RETURN attributes['NumberOfOpenTransactions'] AS openTxns,
       attributes['NumberOfCommittedTransactions'] AS committedTxns,
       attributes['NumberOfRolledBackTransactions'] AS rolledBackTxns;
```

---

## Complete Benchmark Suite

### benchmark.sh

```bash
#!/bin/bash
# Complete benchmark suite

set -e

# Configuration
NEO4J_PASSWORD=${NEO4J_PASSWORD:-"your_password"}
RESULTS_DIR="benchmark_results_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RESULTS_DIR"

echo "=========================================="
echo "COMPREHENSIVE BENCHMARK SUITE"
echo "Results directory: $RESULTS_DIR"
echo "=========================================="

# Function to run single benchmark
run_benchmark() {
    local test_name=$1
    local rust_file=$2
    local result_file="$RESULTS_DIR/${test_name}.json"
    
    echo ""
    echo "=== Running: $test_name ==="
    
    # Clear Neo4j
    docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH (n) DETACH DELETE n;" 2>/dev/null || true
    sleep 2
    
    # Start resource monitoring
    docker stats --no-stream > "$RESULTS_DIR/${test_name}_resources_before.txt"
    
    # Run conversion and capture metrics
    START_TIME=$(date +%s.%N)
    START_CPU=$(docker stats --no-stream --format "{{.CPUPerc}}" $(docker-compose ps -q backend) | tr -d '%')
    START_MEM=$(docker stats --no-stream --format "{{.MemUsage}}" $(docker-compose ps -q backend))
    
    RESPONSE=$(curl -s -X POST -F "code=@$rust_file" http://localhost:8000/convert/)
    
    END_TIME=$(date +%s.%N)
    END_CPU=$(docker stats --no-stream --format "{{.CPUPerc}}" $(docker-compose ps -q backend) | tr -d '%')
    END_MEM=$(docker stats --no-stream --format "{{.MemUsage}}" $(docker-compose ps -q backend))
    
    DURATION=$(echo "$END_TIME - $START_TIME" | bc)
    
    # Capture Neo4j statistics
    sleep 2
    docker stats --no-stream > "$RESULTS_DIR/${test_name}_resources_after.txt"
    
    NODE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH (n) RETURN count(n) AS count;" --format plain 2>/dev/null | tail -1 | tr -d '[:space:]')
    EDGE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH ()-[r]->() RETURN count(r) AS count;" --format plain 2>/dev/null | tail -1 | tr -d '[:space:]')
    
    # Get LLVM-IR file size
    LLVM_SIZE=$(echo "$RESPONSE" | grep -oP '(?<=LLVM-IR file created successfully: ).*(?= \()' | wc -c)
    LLVM_LINES=$(echo "$RESPONSE" | grep -oP '\(\K[0-9]+(?= lines\))')
    
    # Create JSON result
    cat > "$result_file" <<EOF
{
  "test_name": "$test_name",
  "rust_file": "$rust_file",
  "duration_seconds": $DURATION,
  "return_code": $(echo "$RESPONSE" | jq -r '.return_code // 0'),
  "nodes_created": ${NODE_COUNT:-0},
  "edges_created": ${EDGE_COUNT:-0},
  "llvm_ir_lines": ${LLVM_LINES:-0},
  "cpu_before": "$START_CPU",
  "cpu_after": "$END_CPU",
  "memory_before": "$START_MEM",
  "memory_after": "$END_MEM",
  "timestamp": "$(date -Iseconds)"
}
EOF
    
    echo "  Duration: ${DURATION}s"
    echo "  Nodes: ${NODE_COUNT}"
    echo "  Edges: ${EDGE_COUNT}"
    echo "  LLVM-IR lines: ${LLVM_LINES}"
    echo "  Result saved: $result_file"
}

# Run benchmarks
run_benchmark "small" "small.rs"
sleep 5
run_benchmark "medium" "medium.rs"

# Generate summary report
echo ""
echo "=========================================="
echo "GENERATING SUMMARY REPORT"
echo "=========================================="

cat > "$RESULTS_DIR/summary.md" <<'EOF'
# Benchmark Summary

## Results

| Test | Duration (s) | Nodes | Edges | LLVM-IR Lines |
|------|--------------|-------|-------|---------------|
EOF

for json in "$RESULTS_DIR"/*.json; do
    TEST=$(jq -r '.test_name' "$json")
    DUR=$(jq -r '.duration_seconds' "$json")
    NODES=$(jq -r '.nodes_created' "$json")
    EDGES=$(jq -r '.edges_created' "$json")
    LINES=$(jq -r '.llvm_ir_lines' "$json")
    echo "| $TEST | $DUR | $NODES | $EDGES | $LINES |" >> "$RESULTS_DIR/summary.md"
done

cat >> "$RESULTS_DIR/summary.md" <<EOF

## Resource Usage

See individual resource files:
$(ls "$RESULTS_DIR"/*_resources_*.txt | xargs -n1 basename | sed 's/^/- /')

## Detailed Results

$(ls "$RESULTS_DIR"/*.json | xargs -n1 basename | sed 's/^/- /')
EOF

cat "$RESULTS_DIR/summary.md"

echo ""
echo "=========================================="
echo "BENCHMARK COMPLETE"
echo "Results in: $RESULTS_DIR"
echo "=========================================="
```

---

## Comparison Report Generator

### compare_results.sh

```bash
#!/bin/bash
# Compare before/after optimization results

BEFORE_DIR=$1
AFTER_DIR=$2

if [ -z "$BEFORE_DIR" ] || [ -z "$AFTER_DIR" ]; then
    echo "Usage: $0 <before_dir> <after_dir>"
    exit 1
fi

echo "# Performance Comparison Report"
echo ""
echo "**Before**: $BEFORE_DIR"
echo "**After**: $AFTER_DIR"
echo ""

echo "## Duration Comparison"
echo ""
echo "| Test | Before (s) | After (s) | Improvement | % Faster |"
echo "|------|------------|-----------|-------------|----------|"

for before_file in "$BEFORE_DIR"/*.json; do
    test_name=$(jq -r '.test_name' "$before_file")
    after_file="$AFTER_DIR/$(basename $before_file)"
    
    if [ -f "$after_file" ]; then
        before_dur=$(jq -r '.duration_seconds' "$before_file")
        after_dur=$(jq -r '.duration_seconds' "$after_file")
        improvement=$(echo "$before_dur - $after_dur" | bc)
        percent=$(echo "scale=1; 100 * $improvement / $before_dur" | bc)
        
        echo "| $test_name | $before_dur | $after_dur | $improvement | ${percent}% |"
    fi
done

echo ""
echo "## Graph Size Verification"
echo ""
echo "| Test | Before Nodes | After Nodes | Match | Before Edges | After Edges | Match |"
echo "|------|--------------|-------------|-------|--------------|-------------|-------|"

for before_file in "$BEFORE_DIR"/*.json; do
    test_name=$(jq -r '.test_name' "$before_file")
    after_file="$AFTER_DIR/$(basename $before_file)"
    
    if [ -f "$after_file" ]; then
        before_nodes=$(jq -r '.nodes_created' "$before_file")
        after_nodes=$(jq -r '.nodes_created' "$after_file")
        nodes_match=$( [ "$before_nodes" = "$after_nodes" ] && echo "✓" || echo "✗" )
        
        before_edges=$(jq -r '.edges_created' "$before_file")
        after_edges=$(jq -r '.edges_created' "$after_file")
        edges_match=$( [ "$before_edges" = "$after_edges" ] && echo "✓" || echo "✗" )
        
        echo "| $test_name | $before_nodes | $after_nodes | $nodes_match | $before_edges | $after_edges | $edges_match |"
    fi
done
```

Usage:
```bash
./benchmark.sh  # Before optimization
mv benchmark_results_* before_optimization/

# Apply optimizations...

./benchmark.sh  # After optimization
mv benchmark_results_* after_optimization/

./compare_results.sh before_optimization/ after_optimization/ > comparison_report.md
```

---

## Continuous Monitoring Dashboard

### dashboard.sh

```bash
#!/bin/bash
# Real-time monitoring dashboard

while true; do
    clear
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║        /convert Endpoint Performance Dashboard                ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""
    echo "Timestamp: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
    
    echo "━━━ Docker Container Status ━━━"
    docker-compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
    echo ""
    
    echo "━━━ Resource Usage ━━━"
    docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"
    echo ""
    
    echo "━━━ Neo4j Statistics ━━━"
    NODE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH (n) RETURN count(n) AS count;" --format plain 2>/dev/null | tail -1)
    EDGE_COUNT=$(docker exec $(docker-compose ps -q neo4j) cypher-shell -u neo4j -p "$NEO4J_PASSWORD" \
        "MATCH ()-[r]->() RETURN count(r) AS count;" --format plain 2>/dev/null | tail -1)
    echo "  Nodes: $NODE_COUNT"
    echo "  Edges: $EDGE_COUNT"
    echo ""
    
    echo "━━━ Recent Backend Logs (last 5) ━━━"
    docker-compose logs --tail=5 backend 2>/dev/null | tail -5
    echo ""
    
    echo "Press Ctrl+C to exit"
    sleep 5
done
```

---

## Key Metrics to Track

### 1. Performance Metrics
- **Total conversion time** (end-to-end)
- **LLVM-IR generation time** (rustc phase)
- **CPG parsing time** (Java processing)
- **Neo4j import time** (database writes)

### 2. Resource Metrics
- **Memory usage** (peak and average)
- **CPU utilization** (per container)
- **Network I/O** (Neo4j Bolt traffic)
- **Disk I/O** (transaction logs)

### 3. Data Metrics
- **LLVM-IR file size** (bytes and lines)
- **Node count** (CPG graph)
- **Edge count** (CPG relationships)
- **Graph complexity** (avg degree, max depth)

### 4. Quality Metrics
- **Success rate** (% of successful conversions)
- **Node/edge consistency** (before vs after optimization)
- **Error rate** (failed conversions)

---

## Automated Testing

### test_suite.sh

```bash
#!/bin/bash
# Automated test suite for validation

set -e

echo "Running automated test suite..."

# Test 1: Correctness
echo "TEST 1: Verify graph correctness"
./benchmark.sh
# Check that all tests passed (return_code == 0 in JSON)
for json in benchmark_results_*/small.json benchmark_results_*/medium.json; do
    RC=$(jq -r '.return_code' "$json")
    if [ "$RC" != "0" ]; then
        echo "FAIL: $json returned code $RC"
        exit 1
    fi
done
echo "PASS: All conversions successful"

# Test 2: Performance regression
echo "TEST 2: Performance regression check"
# Compare with baseline (if exists)
if [ -d "baseline" ]; then
    ./compare_results.sh baseline/ benchmark_results_*/ | grep "% Faster" | \
        awk '{if ($NF < 0) exit 1}'
    echo "PASS: No performance regression"
else
    echo "SKIP: No baseline for comparison"
fi

# Test 3: Resource usage
echo "TEST 3: Resource usage within limits"
# Check memory doesn't exceed limits
docker stats --no-stream | awk '/backend/ {if ($7 > 90) exit 1}'
docker stats --no-stream | awk '/neo4j/ {if ($7 > 90) exit 1}'
echo "PASS: Memory usage within limits"

echo ""
echo "All tests passed ✓"
```

---

## Summary

This monitoring guide provides:

1. ✅ **Baseline measurement tools** - Establish before optimization metrics
2. ✅ **Real-time monitoring** - Track performance during processing
3. ✅ **Neo4j profiling** - Database-specific metrics
4. ✅ **JVM analysis** - Java garbage collection insights
5. ✅ **Comparison tools** - Before/after optimization validation
6. ✅ **Automated testing** - Regression prevention

**Next Steps**:
1. Run baseline measurements before optimization
2. Apply optimizations from QUICK_OPTIMIZATION_GUIDE.md
3. Run benchmarks again
4. Compare results
5. Iterate if needed
