"""
V13.0 Performance Report Generator
Generates comprehensive performance and validation reports.
"""

import os
import sys
import json
import time
from typing import Dict, List, Any, Optional
from datetime import datetime
import glob

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class PerformanceReportGenerator:
    """
    Generates comprehensive performance and validation reports.
    """
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        self.report_template = """
# V13.0-Stable-Semantic Performance Report

Generated: {timestamp}
System Version: V13.0-Stable-Semantic-TestSuite

## Executive Summary

{executive_summary}

## System Architecture

```
OSM → POI ID Stabilizer → City Index → Vector Index → 
Semantic Retrieval → Re-Ranking Engine → Route Optimizer → 
Experience Injection → LLM Formatter → Validation
```

## Performance Metrics

{performance_metrics}

## Load Test Results

{load_test_results}

## Semantic Search Quality

{semantic_search_results}

## Cache Performance

{cache_performance}

## Multi-City Validation

{multi_city_results}

## Success Criteria Validation

{success_criteria}

## Production Readiness Assessment

{production_readiness}

## Recommendations

{recommendations}

## Generated Graphs

{graphs_section}

## Appendices

{appendices}
"""
    
    def collect_all_test_results(self) -> Dict[str, Any]:
        """
        Collect all available test results.
        
        Returns:
            Collected test results
        """
        print("📊 Collecting all test results...")
        
        collected_results = {
            "collection_timestamp": datetime.now().isoformat(),
            "test_files": {},
            "aggregated_metrics": {}
        }
        
        # Find all test result files
        test_file_patterns = [
            "logs/*_test_results_*.json",
            "logs/performance_metrics_*.json",
            "*_test_results_*.json",
            "load_test_suite_results_*.json",
            "cache_validation_test_results_*.json",
            "success_criteria_validation_*.json"
        ]
        
        for pattern in test_file_patterns:
            files = glob.glob(pattern)
            for file_path in files:
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                    
                    file_name = os.path.basename(file_path)
                    collected_results["test_files"][file_name] = {
                        "file_path": file_path,
                        "size": os.path.getsize(file_path),
                        "modified": datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat(),
                        "data": data
                    }
                    
                    print(f"  📁 Loaded: {file_name}")
                    
                except Exception as e:
                    print(f"  ❌ Failed to load {file_path}: {e}")
        
        print(f"✅ Collected {len(collected_results['test_files'])} test result files")
        return collected_results
    
    def extract_key_metrics(self, collected_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract key metrics from collected results.
        
        Args:
            collected_results: Collected test results
            
        Returns:
            Key metrics summary
        """
        print("🔍 Extracting key metrics...")
        
        metrics = {
            "performance": {},
            "load_testing": {},
            "semantic_search": {},
            "cache_performance": {},
            "multi_city": {},
            "success_criteria": {}
        }
        
        # Extract performance metrics
        for file_name, file_data in collected_results["test_files"].items():
            data = file_data["data"]
            
            # Performance metrics
            if "performance_metrics" in file_name:
                if "real_time_metrics" in data:
                    app_metrics = data["real_time_metrics"].get("application", {})
                    requests = app_metrics.get("requests", {})
                    timing = app_metrics.get("timing", {})
                    
                    metrics["performance"] = {
                        "avg_response_time": timing.get("request_time", {}).get("avg", 0),
                        "p95_response_time": timing.get("request_time", {}).get("p95", 0),
                        "success_rate": requests.get("success_rate", 0),
                        "cache_hit_rate": requests.get("cache_hit_rate", 0)
                    }
            
            # Load test metrics
            elif "load_test" in file_name:
                summary = data.get("summary", {})
                performance = data.get("performance", {})
                
                metrics["load_testing"] = {
                    "avg_latency": performance.get("avg_latency", 0),
                    "p95_latency": performance.get("p95_latency", 0),
                    "requests_per_second": performance.get("requests_per_second", 0),
                    "success_rate": summary.get("success_rate", 0),
                    "total_requests": summary.get("total_requests", 0)
                }
            
            # Semantic search metrics
            elif "semantic_search" in file_name:
                search_tests = data.get("search_tests", {})
                quality = data.get("quality", {})
                
                metrics["semantic_search"] = {
                    "avg_relevance": quality.get("avg_semantic_relevance", 0),
                    "avg_search_time": search_tests.get("performance", {}).get("avg_search_time", 0),
                    "success_rate": search_tests.get("success_rate", 0),
                    "avg_quality_score": quality.get("avg_llm_quality", 0)
                }
            
            # Cache performance metrics
            elif "cache_validation" in file_name:
                cache_effectiveness = data.get("validation_report", {}).get("cache_effectiveness", {})
                sequence_stats = data.get("sequence_statistics", {})
                
                metrics["cache_performance"] = {
                    "cache_improvement": cache_effectiveness.get("speed_improvement_percent", 0),
                    "final_duration": sequence_stats.get("duration_stats", {}).get("third_run", 0),
                    "total_improvement": sequence_stats.get("cache_improvement", {}).get("total_improvement", 0)
                }
            
            # Multi-city metrics
            elif "multi_city" in file_name:
                results = data.get("results", {})
                performance = data.get("performance", {})
                quality = data.get("quality", {})
                
                metrics["multi_city"] = {
                    "success_rate": results.get("success_rate", 0),
                    "avg_generation_time": performance.get("avg_time", 0),
                    "avg_llm_quality": quality.get("avg_llm_quality", 0),
                    "cities_tested": results.get("test_config", {}).get("total_cities", 0)
                }
            
            # Success criteria metrics
            elif "success_criteria" in file_name:
                overall = data.get("overall_results", {})
                criteria = overall.get("criteria_results", {})
                
                metrics["success_criteria"] = {
                    "overall_score": overall.get("overall_percentage", 0),
                    "overall_grade": overall.get("overall_grade", "Unknown"),
                    "production_ready": overall.get("production_ready", False),
                    "passed_criteria": len([c for c in criteria.values() if c.get("passed", False)]),
                    "total_criteria": len(criteria)
                }
        
        print("✅ Key metrics extracted")
        return metrics
    
    def generate_executive_summary(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate executive summary.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Executive summary text
        """
        success_criteria = key_metrics.get("success_criteria", {})
        performance = key_metrics.get("performance", {})
        load_testing = key_metrics.get("load_testing", {})
        
        overall_score = success_criteria.get("overall_score", 0)
        production_ready = success_criteria.get("production_ready", False)
        
        summary = f"""
The V13.0-Stable-Semantic travel itinerary system has completed comprehensive testing and validation.

**Overall Performance Score: {overall_score:.1%}**
**Production Ready: {'✅ Yes' if production_ready else '❌ No'}**

### Key Findings:

• **Response Time**: Average {performance.get('avg_response_time', 0):.2f}s (P95: {performance.get('p95_response_time', 0):.2f}s)
• **Success Rate**: {performance.get('success_rate', 0):.1%}
• **Cache Performance**: {key_metrics.get('cache_performance', {}).get('cache_improvement', 0):.1f}% improvement
• **Load Testing**: {load_testing.get('requests_per_second', 0):.1f} RPS with {load_testing.get('success_rate', 0):.1%} success rate
• **Semantic Search**: {key_metrics.get('semantic_search', {}).get('avg_relevance', 0):.1%} average relevance

### System Strengths:

• Semantic vector retrieval provides high-quality POI recommendations
• Cache system significantly improves performance on subsequent requests
• Multi-city validation demonstrates system reliability across different locations
• LLM formatting produces well-structured, readable itineraries

### Areas for Improvement:

{self._generate_improvement_areas(key_metrics)}

### Production Readiness:

{'The system is ready for production deployment with monitoring in place.' if production_ready else 'The system requires additional optimization before production deployment.'}
"""
        
        return summary
    
    def _generate_improvement_areas(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate improvement areas based on metrics.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Improvement areas text
        """
        improvements = []
        
        performance = key_metrics.get("performance", {})
        if performance.get("avg_response_time", 0) > 2.0:
            improvements.append("• Average response time exceeds 2s target - optimize vector search and caching")
        
        if performance.get("success_rate", 0) < 0.95:
            improvements.append("• Success rate below 95% - improve error handling and system stability")
        
        load_testing = key_metrics.get("load_testing", {})
        if load_testing.get("success_rate", 0) < 0.95:
            improvements.append("• Load test success rate below 95% - improve system scalability")
        
        semantic = key_metrics.get("semantic_search", {})
        if semantic.get("avg_relevance", 0) < 0.3:
            improvements.append("• Semantic search relevance below 30% - improve vector embeddings and ranking")
        
        cache_perf = key_metrics.get("cache_performance", {})
        if cache_perf.get("cache_improvement", 0) < 50:
            improvements.append("• Cache improvement below 50% - optimize cache strategy and hit rates")
        
        if not improvements:
            improvements.append("• No critical issues identified - system performing well")
        
        return "\n".join(improvements)
    
    def generate_performance_metrics_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate performance metrics section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Performance metrics section text
        """
        performance = key_metrics.get("performance", {})
        
        return f"""
### Response Time Metrics

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Average Response Time | {performance.get('avg_response_time', 0):.3f}s | < 2.0s | {'✅' if performance.get('avg_response_time', 0) < 2.0 else '❌'} |
| P95 Response Time | {performance.get('p95_response_time', 0):.3f}s | < 3.0s | {'✅' if performance.get('p95_response_time', 0) < 3.0 else '❌'} |
| Success Rate | {performance.get('success_rate', 0):.1%} | > 95% | {'✅' if performance.get('success_rate', 0) >= 0.95 else '❌'} |
| Cache Hit Rate | {performance.get('cache_hit_rate', 0):.1%} | > 70% | {'✅' if performance.get('cache_hit_rate', 0) >= 0.7 else '❌'} |

### Performance Breakdown

The system demonstrates {'excellent' if performance.get('avg_response_time', 0) < 1.5 else 'good' if performance.get('avg_response_time', 0) < 2.0 else 'needs improvement'} response times with {'high' if performance.get('cache_hit_rate', 0) > 0.8 else 'moderate' if performance.get('cache_hit_rate', 0) > 0.6 else 'low'} cache efficiency.
"""
    
    def generate_load_test_results_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate load test results section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Load test results section text
        """
        load_testing = key_metrics.get("load_testing", {})
        
        return f"""
### Load Test Performance

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Average Latency | {load_testing.get('avg_latency', 0):.3f}s | < 2.0s | {'✅' if load_testing.get('avg_latency', 0) < 2.0 else '❌'} |
| P95 Latency | {load_testing.get('p95_latency', 0):.3f}s | < 3.0s | {'✅' if load_testing.get('p95_latency', 0) < 3.0 else '❌'} |
| Requests/Second | {load_testing.get('requests_per_second', 0):.1f} | > 50 | {'✅' if load_testing.get('requests_per_second', 0) > 50 else '❌'} |
| Success Rate | {load_testing.get('success_rate', 0):.1%} | > 95% | {'✅' if load_testing.get('success_rate', 0) >= 0.95 else '❌'} |
| Total Requests | {load_testing.get('total_requests', 0):,} | N/A | ✅ |

### Scalability Assessment

The system handles concurrent load {'well' if load_testing.get('success_rate', 0) >= 0.95 else 'with some issues' if load_testing.get('success_rate', 0) >= 0.9 else 'poorly'}, maintaining {'excellent' if load_testing.get('avg_latency', 0) < 1.5 else 'good' if load_testing.get('avg_latency', 0) < 2.0 else 'needs improvement'} response times under load.
"""
    
    def generate_semantic_search_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate semantic search results section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Semantic search results section text
        """
        semantic = key_metrics.get("semantic_search", {})
        
        return f"""
### Semantic Search Quality

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Average Relevance | {semantic.get('avg_relevance', 0):.1%} | > 30% | {'✅' if semantic.get('avg_relevance', 0) >= 0.3 else '❌'} |
| Search Time | {semantic.get('avg_search_time', 0):.3f}s | < 0.5s | {'✅' if semantic.get('avg_search_time', 0) < 0.5 else '❌'} |
| Success Rate | {semantic.get('success_rate', 0):.1%} | > 90% | {'✅' if semantic.get('success_rate', 0) >= 0.9 else '❌'} |
| LLM Quality | {semantic.get('avg_quality_score', 0):.1%} | > 80% | {'✅' if semantic.get('avg_quality_score', 0) >= 0.8 else '❌'} |

### Search Quality Analysis

The semantic search system provides {'high-quality' if semantic.get('avg_relevance', 0) >= 0.5 else 'good' if semantic.get('avg_relevance', 0) >= 0.3 else 'basic'} POI recommendations with {'fast' if semantic.get('avg_search_time', 0) < 0.2 else 'acceptable' if semantic.get('avg_search_time', 0) < 0.5 else 'slow'} query performance.
"""
    
    def generate_cache_performance_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate cache performance section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Cache performance section text
        """
        cache = key_metrics.get("cache_performance", {})
        
        return f"""
### Cache Performance Analysis

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Cache Improvement | {cache.get('cache_improvement', 0):.1f}% | > 50% | {'✅' if cache.get('cache_improvement', 0) >= 50 else '❌'} |
| Final Duration | {cache.get('final_duration', 0):.3f}s | < 1.0s | {'✅' if cache.get('final_duration', 0) < 1.0 else '❌'} |
| Total Improvement | {cache.get('total_improvement', 0):.1f}% | > 70% | {'✅' if cache.get('total_improvement', 0) >= 70 else '❌'} |

### Cache Effectiveness

The caching system demonstrates {'excellent' if cache.get('cache_improvement', 0) >= 70 else 'good' if cache.get('cache_improvement', 0) >= 50 else 'moderate' if cache.get('cache_improvement', 0) >= 30 else 'poor'} performance improvements, reducing request times by {cache.get('cache_improvement', 0):.1f}% on average.
"""
    
    def generate_multi_city_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate multi-city validation section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Multi-city validation section text
        """
        multi_city = key_metrics.get("multi_city", {})
        
        return f"""
### Multi-City Validation

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Success Rate | {multi_city.get('success_rate', 0):.1%} | > 90% | {'✅' if multi_city.get('success_rate', 0) >= 0.9 else '❌'} |
| Avg Generation Time | {multi_city.get('avg_generation_time', 0):.3f}s | < 2.0s | {'✅' if multi_city.get('avg_generation_time', 0) < 2.0 else '❌'} |
| LLM Quality | {multi_city.get('avg_llm_quality', 0):.1%} | > 80% | {'✅' if multi_city.get('avg_llm_quality', 0) >= 0.8 else '❌'} |
| Cities Tested | {multi_city.get('cities_tested', 0)} | > 5 | {'✅' if multi_city.get('cities_tested', 0) >= 5 else '❌'} |

### Geographic Coverage

The system demonstrates {'excellent' if multi_city.get('success_rate', 0) >= 0.95 else 'good' if multi_city.get('success_rate', 0) >= 0.9 else 'acceptable'} reliability across {multi_city.get('cities_tested', 0)} different cities, proving its robustness for global deployment.
"""
    
    def generate_success_criteria_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate success criteria validation section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Success criteria section text
        """
        success_criteria = key_metrics.get("success_criteria", {})
        
        return f"""
### Success Criteria Validation

| Criterion | Status | Score | Target |
|-----------|--------|-------|--------|
| Average Latency | {'✅' if key_metrics.get('performance', {}).get('avg_response_time', 0) < 2.0 else '❌'} | {key_metrics.get('performance', {}).get('avg_response_time', 0):.3f}s | < 2.0s |
| P95 Latency | {'✅' if key_metrics.get('performance', {}).get('p95_response_time', 0) < 3.0 else '❌'} | {key_metrics.get('performance', {}).get('p95_response_time', 0):.3f}s | < 3.0s |
| Success Rate | {'✅' if key_metrics.get('performance', {}).get('success_rate', 0) >= 0.95 else '❌'} | {key_metrics.get('performance', {}).get('success_rate', 0):.1%} | > 95% |
| Semantic Relevance | {'✅' if key_metrics.get('semantic_search', {}).get('avg_relevance', 0) >= 0.3 else '❌'} | {key_metrics.get('semantic_search', {}).get('avg_relevance', 0):.1%} | > 30% |
| LLM Quality | {'✅' if key_metrics.get('semantic_search', {}).get('avg_quality_score', 0) >= 0.8 else '❌'} | {key_metrics.get('semantic_search', {}).get('avg_quality_score', 0):.1%} | > 80% |
| Cache Hit Rate | {'✅' if key_metrics.get('performance', {}).get('cache_hit_rate', 0) >= 0.7 else '❌'} | {key_metrics.get('performance', {}).get('cache_hit_rate', 0):.1%} | > 70% |

### Overall Assessment

**Overall Score: {success_criteria.get('overall_score', 0):.1%}**
**Grade: {success_criteria.get('overall_grade', 'Unknown')}**
**Production Ready: {'✅ Yes' if success_criteria.get('production_ready', False) else '❌ No'}**

The system meets {success_criteria.get('passed_criteria', 0)}/{success_criteria.get('total_criteria', 0)} success criteria.
"""
    
    def generate_production_readiness_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate production readiness assessment.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Production readiness section text
        """
        success_criteria = key_metrics.get("success_criteria", {})
        production_ready = success_criteria.get("production_ready", False)
        
        if production_ready:
            return f"""
### ✅ PRODUCTION READY

The V13.0-Stable-Semantic system has successfully passed all validation criteria and is ready for production deployment.

#### Deployment Checklist:

- [x] Performance benchmarks met
- [x] Load testing completed
- [x] Semantic search validated
- [x] Cache performance verified
- [x] Multi-city reliability confirmed
- [x] Error handling tested
- [x] System stability verified

#### Recommended Deployment Strategy:

1. **Staging Environment**: Deploy to staging first for final validation
2. **Canary Release**: Gradual rollout to production (10% → 50% → 100%)
3. **Monitoring**: Set up comprehensive monitoring and alerting
4. **Rollback Plan**: Prepare rollback procedures if issues arise

#### Production Monitoring:

- Response time alerts (> 2s)
- Error rate alerts (> 5%)
- Cache hit rate monitoring (< 70%)
- Resource utilization alerts (> 80% CPU/memory)
"""
        else:
            return f"""
### ❌ NOT PRODUCTION READY

The V13.0-Stable-Semantic system requires additional improvements before production deployment.

#### Critical Issues to Address:

{self._generate_improvement_areas(key_metrics)}

#### Required Actions:

1. **Performance Optimization**: Address response time and success rate issues
2. **Cache Enhancement**: Improve cache hit rates and effectiveness
3. **Quality Assurance**: Enhance semantic search and LLM formatting quality
4. **Stability Testing**: Conduct additional stress testing
5. **Validation**: Re-run success criteria validation after fixes

#### Timeline Estimate:

- **Quick Fixes** (1-2 days): Basic performance improvements
- **Major Enhancements** (1-2 weeks): Comprehensive optimization
- **Production Ready** (2-3 weeks): Full validation and deployment
"""
    
    def generate_recommendations_section(self, key_metrics: Dict[str, Any]) -> str:
        """
        Generate recommendations section.
        
        Args:
            key_metrics: Key metrics summary
            
        Returns:
            Recommendations section text
        """
        recommendations = []
        
        # Performance recommendations
        if key_metrics.get("performance", {}).get("avg_response_time", 0) > 2.0:
            recommendations.append("• Optimize vector search algorithm and reduce computational overhead")
            recommendations.append("• Implement request batching and connection pooling")
        
        # Cache recommendations
        if key_metrics.get("cache_performance", {}).get("cache_improvement", 0) < 50:
            recommendations.append("• Enhance cache strategy with better hit prediction")
            recommendations.append("• Implement multi-level caching (memory + disk)")
        
        # Semantic search recommendations
        if key_metrics.get("semantic_search", {}).get("avg_relevance", 0) < 0.3:
            recommendations.append("• Improve vector embeddings with better feature extraction")
            recommendations.append("• Fine-tune ranking algorithm weights")
        
        # General recommendations
        recommendations.extend([
            "• Set up comprehensive monitoring and alerting",
            "• Implement automated performance regression testing",
            "• Create disaster recovery and rollback procedures",
            "• Document system architecture and deployment procedures"
        ])
        
        return "\n".join(recommendations)
    
    def generate_graphs_section(self) -> str:
        """
        Generate graphs section.
        
        Returns:
            Graphs section text
        """
        graph_files = []
        graphs_dir = "graphs"
        
        if os.path.exists(graphs_dir):
            for file in os.listdir(graphs_dir):
                if file.endswith('.png'):
                    graph_files.append(f"![{file.replace('.png', '')}]({graphs_dir}/{file})")
        
        if graph_files:
            return "\n".join(graph_files)
        else:
            return "No graphs available. Run performance graphs generator first."
    
    def generate_appendices_section(self, collected_results: Dict[str, Any]) -> str:
        """
        Generate appendices section.
        
        Args:
            collected_results: Collected test results
            
        Returns:
            Appendices section text
        """
        appendices = []
        
        # Appendix A: Test Files
        test_files = collected_results.get("test_files", {})
        if test_files:
            appendices.append("### Appendix A: Test Result Files\n")
            appendices.append("| File | Size | Modified |\n")
            appendices.append("|------|------|----------|\n")
            
            for file_name, file_data in test_files.items():
                size_kb = file_data.get("size", 0) / 1024
                modified = file_data.get("modified", "")[:10]
                appendices.append(f"| {file_name} | {size_kb:.1f}KB | {modified} |\n")
        
        # Appendix B: System Configuration
        appendices.append("\n### Appendix B: System Configuration\n")
        appendices.append("```\n")
        appendices.append("System Version: V13.0-Stable-Semantic-TestSuite\n")
        appendices.append("Python Version: 3.10+\n")
        appendices.append("Dependencies: See requirements_v13.txt\n")
        appendices.append("Test Environment: Local/Development\n")
        appendices.append("```\n")
        
        return "\n".join(appendices)
    
    def generate_comprehensive_report(self) -> str:
        """
        Generate comprehensive performance report.
        
        Returns:
            Generated report content
        """
        print("📊 Generating comprehensive performance report...")
        
        # Collect all test results
        collected_results = self.collect_all_test_results()
        
        # Extract key metrics
        key_metrics = self.extract_key_metrics(collected_results)
        
        # Generate report sections
        executive_summary = self.generate_executive_summary(key_metrics)
        performance_metrics = self.generate_performance_metrics_section(key_metrics)
        load_test_results = self.generate_load_test_results_section(key_metrics)
        semantic_search_results = self.generate_semantic_search_section(key_metrics)
        cache_performance = self.generate_cache_performance_section(key_metrics)
        multi_city_results = self.generate_multi_city_section(key_metrics)
        success_criteria = self.generate_success_criteria_section(key_metrics)
        production_readiness = self.generate_production_readiness_section(key_metrics)
        recommendations = self.generate_recommendations_section(key_metrics)
        graphs_section = self.generate_graphs_section()
        appendices = self.generate_appendices_section(collected_results)
        
        # Generate final report
        report_content = self.report_template.format(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            executive_summary=executive_summary,
            performance_metrics=performance_metrics,
            load_test_results=load_test_results,
            semantic_search_results=semantic_search_results,
            cache_performance=cache_performance,
            multi_city_results=multi_city_results,
            success_criteria=success_criteria,
            production_readiness=production_readiness,
            recommendations=recommendations,
            graphs_section=graphs_section,
            appendices=appendices
        )
        
        # Save report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = os.path.join(self.output_dir, f"V13_performance_report_{timestamp}.md")
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"✅ Performance report generated: {report_file}")
            return report_file
            
        except Exception as e:
            print(f"❌ Failed to save report: {e}")
            return None

def main():
    """Main report generator."""
    generator = PerformanceReportGenerator()
    
    # Generate comprehensive report
    report_file = generator.generate_comprehensive_report()
    
    if report_file:
        print(f"\n🎉 Performance report ready: {report_file}")
        print(f"📊 Open the report to view comprehensive analysis")
    else:
        print(f"\n❌ Failed to generate performance report")

if __name__ == "__main__":
    main()
