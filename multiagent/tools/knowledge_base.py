"""Knowledge base tool for MultiAgent-Flow framework."""

import asyncio
import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union
import logging

from .base import BaseTool, ToolExecutionError, ToolValidationError
from ..config.tool_config import ToolConfig
from ..utils.logging_config import get_logger


class KnowledgeItem:
    """Knowledge base item."""
    
    def __init__(
        self,
        content: str,
        title: str = "",
        category: str = "general",
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        item_id: Optional[str] = None
    ):
        self.id = item_id or str(uuid.uuid4())
        self.content = content
        self.title = title or content[:50] + "..." if len(content) > 50 else content
        self.category = category
        self.tags = tags or []
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.updated_at = self.created_at
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'content': self.content,
            'title': self.title,
            'category': self.category,
            'tags': self.tags,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeItem':
        """Create from dictionary."""
        item = cls(
            content=data['content'],
            title=data.get('title', ''),
            category=data.get('category', 'general'),
            tags=data.get('tags', []),
            metadata=data.get('metadata', {}),
            item_id=data.get('id')
        )
        
        if 'created_at' in data:
            item.created_at = datetime.fromisoformat(data['created_at'])
        if 'updated_at' in data:
            item.updated_at = datetime.fromisoformat(data['updated_at'])
            
        return item


class KnowledgeBase(BaseTool):
    """Knowledge base tool for storing and retrieving information."""
    
    def __init__(
        self,
        name: str = "knowledge_base",
        config: Optional[ToolConfig] = None,
        data_file: Optional[str] = None,
        max_results: int = 10
    ):
        super().__init__(name, config)
        
        self.data_file = data_file or "knowledge_base.json"
        self.max_results = max_results
        
        # 内存存储
        self.knowledge_data: Dict[str, KnowledgeItem] = {}
        self.index: Dict[str, Set[str]] = {}  # 词汇索引
        self.category_index: Dict[str, Set[str]] = {}  # 分类索引
        self.tag_index: Dict[str, Set[str]] = {}  # 标签索引
        
        # 资源管理
        self._file_lock = asyncio.Lock()
        self._index_lock = asyncio.Lock()
    
    async def _setup(self) -> None:
        """Setup knowledge base resources."""
        await self._load_data()
        await self._build_indexes()
        self.logger.info(f"知识库初始化完成，加载了 {len(self.knowledge_data)} 条记录")
    
    async def _teardown(self) -> None:
        """Teardown knowledge base resources."""
        try:
            await self._save_data()
            self.knowledge_data.clear()
            self.index.clear()
            self.category_index.clear()
            self.tag_index.clear()
            self.logger.info("知识库资源清理完成")
        except Exception as e:
            self.logger.error(f"清理知识库资源时出错: {e}")
    
    async def _tool_health_check(self) -> bool:
        """知识库特定健康检查"""
        try:
            # 检查数据完整性
            if not isinstance(self.knowledge_data, dict):
                return False
            
            # 检查索引一致性
            indexed_items = set()
            for item_ids in self.index.values():
                indexed_items.update(item_ids)
            
            actual_items = set(self.knowledge_data.keys())
            if indexed_items != actual_items:
                self.logger.warning("索引与数据不一致，需要重建索引")
                await self._build_indexes()
            
            return True
            
        except Exception as e:
            self.logger.error(f"知识库健康检查失败: {e}")
            return False
    
    async def _load_data(self) -> None:
        """Load data from file."""
        if not os.path.exists(self.data_file):
            self.logger.info(f"数据文件 {self.data_file} 不存在，创建新的知识库")
            return
        
        try:
            async with self._file_lock:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                for item_data in data:
                    item = KnowledgeItem.from_dict(item_data)
                    self.knowledge_data[item.id] = item
                    
        except Exception as e:
            self.logger.error(f"加载知识库数据失败: {e}")
            raise ToolExecutionError(f"Failed to load knowledge base: {e}")
    
    async def _save_data(self) -> None:
        """Save data to file."""
        try:
            async with self._file_lock:
                data = [item.to_dict() for item in self.knowledge_data.values()]
                
                # 创建备份
                if os.path.exists(self.data_file):
                    backup_file = f"{self.data_file}.backup"
                    os.rename(self.data_file, backup_file)
                
                with open(self.data_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                    
        except Exception as e:
            self.logger.error(f"保存知识库数据失败: {e}")
            raise ToolExecutionError(f"Failed to save knowledge base: {e}")
    
    async def _build_indexes(self) -> None:
        """Build search indexes."""
        async with self._index_lock:
            self.index.clear()
            self.category_index.clear()
            self.tag_index.clear()
            
            for item_id, item in self.knowledge_data.items():
                # 构建词汇索引
                words = self._extract_words(item.content + " " + item.title)
                for word in words:
                    if word not in self.index:
                        self.index[word] = set()
                    self.index[word].add(item_id)
                
                # 构建分类索引
                if item.category not in self.category_index:
                    self.category_index[item.category] = set()
                self.category_index[item.category].add(item_id)
                
                # 构建标签索引
                for tag in item.tags:
                    if tag not in self.tag_index:
                        self.tag_index[tag] = set()
                    self.tag_index[tag].add(item_id)
    
    def _extract_words(self, text: str) -> List[str]:
        """Extract words from text for indexing."""
        import re
        # 简单的分词，实际应用中可以使用更复杂的分词器
        words = re.findall(r'\b\w+\b', text.lower())
        return [word for word in words if len(word) > 2]  # 过滤短词
    
    async def execute(self, action: str, **kwargs) -> Dict[str, Any]:
        """Execute knowledge base operations.
        
        Args:
            action: Action to perform (search, add, update, delete, get)
            **kwargs: Action-specific parameters
            
        Returns:
            Operation result
        """
        if action == "search":
            query = kwargs.get('query', '')
            max_results = kwargs.get('max_results', self.max_results)
            category = kwargs.get('category')
            tags = kwargs.get('tags', [])
            return await self.search(query, max_results, category, tags)
            
        elif action == "add":
            item_data = kwargs.get('item_data', {})
            return await self.add_knowledge(item_data)
            
        elif action == "update":
            item_id = kwargs.get('item_id')
            updates = kwargs.get('updates', {})
            return await self.update_knowledge(item_id, updates)
            
        elif action == "delete":
            item_id = kwargs.get('item_id')
            return await self.delete_knowledge(item_id)
            
        elif action == "get":
            item_id = kwargs.get('item_id')
            return await self.get_knowledge(item_id)
            
        elif action == "list_categories":
            return await self.list_categories()
            
        elif action == "list_tags":
            return await self.list_tags()
            
        else:
            raise ToolValidationError(f"不支持的操作: {action}")
    
    async def search(
        self,
        query: str,
        max_results: int = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Search knowledge base."""
        if not query.strip():
            raise ToolValidationError("查询不能为空")
        
        max_results = max_results or self.max_results
        results = []
        
        try:
            # 提取查询词汇
            query_words = self._extract_words(query)
            if not query_words:
                return {"results": [], "total": 0, "query": query}
            
            # 计算相关性分数
            item_scores = {}
            
            for word in query_words:
                if word in self.index:
                    for item_id in self.index[word]:
                        if item_id not in item_scores:
                            item_scores[item_id] = 0
                        item_scores[item_id] += 1
            
            # 过滤条件
            filtered_items = []
            for item_id, score in item_scores.items():
                item = self.knowledge_data[item_id]
                
                # 分类过滤
                if category and item.category != category:
                    continue
                
                # 标签过滤
                if tags and not any(tag in item.tags for tag in tags):
                    continue
                
                filtered_items.append((item_id, score))
            
            # 按分数排序
            filtered_items.sort(key=lambda x: x[1], reverse=True)
            
            # 构建结果
            for item_id, score in filtered_items[:max_results]:
                item = self.knowledge_data[item_id]
                results.append({
                    "id": item.id,
                    "title": item.title,
                    "content": item.content,
                    "category": item.category,
                    "tags": item.tags,
                    "score": score,
                    "created_at": item.created_at.isoformat()
                })
            
            return {
                "results": results,
                "total": len(filtered_items),
                "query": query,
                "returned": len(results)
            }
            
        except Exception as e:
            self.logger.error(f"搜索知识库失败: {e}")
            raise ToolExecutionError(f"Search failed: {e}")
    
    async def add_knowledge(self, item_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add knowledge item."""
        try:
            # 验证必需字段
            if 'content' not in item_data:
                raise ToolValidationError("缺少必需字段: content")
            
            # 创建知识项
            item = KnowledgeItem(
                content=item_data['content'],
                title=item_data.get('title', ''),
                category=item_data.get('category', 'general'),
                tags=item_data.get('tags', []),
                metadata=item_data.get('metadata', {})
            )
            
            # 添加到存储
            self.knowledge_data[item.id] = item
            
            # 更新索引
            await self._update_item_index(item)
            
            # 保存数据
            await self._save_data()
            
            self.logger.info(f"添加知识项: {item.id}")
            
            return {
                "success": True,
                "item_id": item.id,
                "message": "知识项添加成功"
            }
            
        except ToolValidationError:
            raise
        except Exception as e:
            self.logger.error(f"添加知识项失败: {e}")
            raise ToolExecutionError(f"Failed to add knowledge: {e}")
    
    async def _update_item_index(self, item: KnowledgeItem) -> None:
        """Update indexes for a single item."""
        async with self._index_lock:
            item_id = item.id
            
            # 更新词汇索引
            words = self._extract_words(item.content + " " + item.title)
            for word in words:
                if word not in self.index:
                    self.index[word] = set()
                self.index[word].add(item_id)
            
            # 更新分类索引
            if item.category not in self.category_index:
                self.category_index[item.category] = set()
            self.category_index[item.category].add(item_id)
            
            # 更新标签索引
            for tag in item.tags:
                if tag not in self.tag_index:
                    self.tag_index[tag] = set()
                self.tag_index[tag].add(item_id)
    
    async def update_knowledge(self, item_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update knowledge item."""
        if item_id not in self.knowledge_data:
            raise ToolValidationError(f"知识项不存在: {item_id}")
        
        try:
            item = self.knowledge_data[item_id]
            
            # 更新字段
            if 'content' in updates:
                item.content = updates['content']
            if 'title' in updates:
                item.title = updates['title']
            if 'category' in updates:
                item.category = updates['category']
            if 'tags' in updates:
                item.tags = updates['tags']
            if 'metadata' in updates:
                item.metadata.update(updates['metadata'])
            
            item.updated_at = datetime.now()
            
            # 重建索引（简单方式，实际可以优化）
            await self._build_indexes()
            
            # 保存数据
            await self._save_data()
            
            self.logger.info(f"更新知识项: {item_id}")
            
            return {
                "success": True,
                "item_id": item_id,
                "message": "知识项更新成功"
            }
            
        except Exception as e:
            self.logger.error(f"更新知识项失败: {e}")
            raise ToolExecutionError(f"Failed to update knowledge: {e}")
    
    async def delete_knowledge(self, item_id: str) -> Dict[str, Any]:
        """Delete knowledge item."""
        if item_id not in self.knowledge_data:
            raise ToolValidationError(f"知识项不存在: {item_id}")
        
        try:
            # 删除数据
            del self.knowledge_data[item_id]
            
            # 重建索引
            await self._build_indexes()
            
            # 保存数据
            await self._save_data()
            
            self.logger.info(f"删除知识项: {item_id}")
            
            return {
                "success": True,
                "item_id": item_id,
                "message": "知识项删除成功"
            }
            
        except Exception as e:
            self.logger.error(f"删除知识项失败: {e}")
            raise ToolExecutionError(f"Failed to delete knowledge: {e}")
    
    async def get_knowledge(self, item_id: str) -> Dict[str, Any]:
        """Get knowledge item by ID."""
        if item_id not in self.knowledge_data:
            raise ToolValidationError(f"知识项不存在: {item_id}")
        
        item = self.knowledge_data[item_id]
        return {
            "success": True,
            "item": item.to_dict()
        }
    
    async def list_categories(self) -> Dict[str, Any]:
        """List all categories."""
        categories = list(self.category_index.keys())
        return {
            "success": True,
            "categories": categories,
            "total": len(categories)
        }
    
    async def list_tags(self) -> Dict[str, Any]:
        """List all tags."""
        tags = list(self.tag_index.keys())
        return {
            "success": True,
            "tags": tags,
            "total": len(tags)
        }
    
    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Get parameter schema."""
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["search", "add", "update", "delete", "get", "list_categories", "list_tags"],
                    "description": "操作类型"
                },
                "query": {
                    "type": "string",
                    "description": "搜索查询（用于search操作）"
                },
                "item_data": {
                    "type": "object",
                    "description": "知识项数据（用于add操作）"
                },
                "item_id": {
                    "type": "string",
                    "description": "知识项ID（用于update、delete、get操作）"
                },
                "updates": {
                    "type": "object",
                    "description": "更新数据（用于update操作）"
                },
                "max_results": {
                    "type": "integer",
                    "description": "最大结果数量"
                },
                "category": {
                    "type": "string",
                    "description": "分类过滤"
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "标签过滤"
                }
            },
            "required": ["action"]
        }
    
    def _get_return_schema(self) -> Dict[str, Any]:
        """Get return schema."""
        return {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "results": {"type": "array"},
                "total": {"type": "integer"},
                "message": {"type": "string"}
            }
        }