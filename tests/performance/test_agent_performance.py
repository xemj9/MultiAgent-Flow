import pytest
import time
import asyncio
import psutil
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiagent.agents.chinese_agent import ChineseAgent
from multiagent.agents.business_agent import BusinessAgent
from multiagent.agents.customer_service_agent import CustomerServiceAgent
from multiagent.config.settings import Settings


class TestAgentPerformance:
    """智能体性能测试类"""
    
    @pytest.fixture(autouse=True)
    def setup_method(self):
        """测试前设置"""
        self.settings = Settings()
        self.chinese_agent = ChineseAgent(self.settings.get_agent_config("chinese_agent"))
        self.business_agent = BusinessAgent(self.settings.get_agent_config("business_agent"))
        self.customer_service_agent = CustomerServiceAgent(self.settings.get_agent_config("customer_service"))
        
        # 测试数据
        self.test_texts = [
            "这是一个中文文本处理测试",
            "请分析这个业务数据的趋势",
            "客户询问产品的退换货政策",
            "我需要了解公司的服务流程",
            "请帮我处理这个复杂的中文语句，包含多种语法结构和专业术语"
        ]
    
    def test_single_request_response_time(self):
        """测试单个请求的响应时间"""
        for agent_name, agent in [("ChineseAgent", self.chinese_agent), 
                                  ("BusinessAgent", self.business_agent),
                                  ("CustomerServiceAgent", self.customer_service_agent)]:
            
            start_time = time.time()
            response = agent.process(self.test_texts[0])
            end_time = time.time()
            
            response_time = end_time - start_time
            print(f"{agent_name} 响应时间: {response_time:.3f}秒")
            
            # 断言响应时间应该在合理范围内（5秒以内）
            assert response_time < 5.0, f"{agent_name} 响应时间过长: {response_time:.3f}秒"
            assert response is not None, f"{agent_name} 返回空响应"
    
    def test_concurrent_requests_performance(self):
        """测试并发请求性能"""
        def process_request(agent, text):
            start_time = time.time()
            result = agent.process(text)
            end_time = time.time()
            return end_time - start_time, result
        
        # 测试ChineseAgent并发性能
        concurrent_count = 5
        with ThreadPoolExecutor(max_workers=concurrent_count) as executor:
            futures = []
            for i in range(concurrent_count):
                future = executor.submit(process_request, self.chinese_agent, self.test_texts[i % len(self.test_texts)])
                futures.append(future)
            
            response_times = []
            for future in as_completed(futures):
                response_time, result = future.result()
                response_times.append(response_time)
                assert result is not None, "并发请求返回空响应"
            
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            
            print(f"并发请求平均响应时间: {avg_response_time:.3f}秒")
            print(f"并发请求最大响应时间: {max_response_time:.3f}秒")
            
            # 断言并发性能
            assert avg_response_time < 6.0, f"并发平均响应时间过长: {avg_response_time:.3f}秒"
            assert max_response_time < 10.0, f"并发最大响应时间过长: {max_response_time:.3f}秒"
    
    def test_memory_leak_detection(self):
        """测试内存泄漏检测"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 执行多次处理操作
        for i in range(50):
            self.chinese_agent.process(self.test_texts[i % len(self.test_texts)])
            
            # 每10次检查一次内存
            if i % 10 == 0:
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_increase = current_memory - initial_memory
                print(f"第{i}次处理后内存使用: {current_memory:.2f}MB (增长: {memory_increase:.2f}MB)")
        
        final_memory = process.memory_info().rss / 1024 / 1024
        total_memory_increase = final_memory - initial_memory
        
        print(f"总内存增长: {total_memory_increase:.2f}MB")
        
        # 断言内存增长应该在合理范围内（100MB以内）
        assert total_memory_increase < 100, f"内存泄漏检测失败，内存增长过多: {total_memory_increase:.2f}MB"
    
    def test_stress_testing(self):
        """压力测试"""
        stress_duration = 30  # 30秒压力测试
        request_count = 0
        error_count = 0
        start_time = time.time()
        
        def stress_worker():
            nonlocal request_count, error_count
            while time.time() - start_time < stress_duration:
                try:
                    result = self.chinese_agent.process(self.test_texts[request_count % len(self.test_texts)])
                    if result is None:
                        error_count += 1
                    request_count += 1
                except Exception as e:
                    error_count += 1
                    print(f"压力测试错误: {e}")
                time.sleep(0.1)  # 避免过度压力
        
        # 启动多个压力测试线程
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=stress_worker)
            thread.start()
            threads.append(thread)
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        actual_duration = time.time() - start_time
        requests_per_second = request_count / actual_duration
        error_rate = error_count / request_count if request_count > 0 else 0
        
        print(f"压力测试结果:")
        print(f"  总请求数: {request_count}")
        print(f"  错误数: {error_count}")
        print(f"  每秒请求数: {requests_per_second:.2f}")
        print(f"  错误率: {error_rate:.2%}")
        
        # 断言压力测试结果
        assert request_count > 0, "压力测试未执行任何请求"
        assert error_rate < 0.1, f"错误率过高: {error_rate:.2%}"
        assert requests_per_second > 0.5, f"吞吐量过低: {requests_per_second:.2f} req/s"
    
    def test_agent_initialization_performance(self):
        """测试智能体初始化性能"""
        agent_classes = [
            ("ChineseAgent", ChineseAgent),
            ("BusinessAgent", BusinessAgent),
            ("CustomerServiceAgent", CustomerServiceAgent)
        ]
        
        for agent_name, agent_class in agent_classes:
            start_time = time.time()
            agent = agent_class(self.settings.get_agent_config(agent_name.lower()))
            end_time = time.time()
            
            init_time = end_time - start_time
            print(f"{agent_name} 初始化时间: {init_time:.3f}秒")
            
            # 断言初始化时间应该在合理范围内（3秒以内）
            assert init_time < 3.0, f"{agent_name} 初始化时间过长: {init_time:.3f}秒"
            assert agent is not None, f"{agent_name} 初始化失败"


if __name__ == "__main__":
    pytest.main(["-v", __file__])