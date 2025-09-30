"""HTTP Client tool for making web requests."""

import asyncio
import aiohttp
import json
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin, urlparse
import ssl
from datetime import datetime

from .base import BaseTool, tool, ToolExecutionError


@tool(name="http_client")
class HTTPClient(BaseTool):
    """HTTP客户端工具，用于发送HTTP请求和处理响应。"""
    
    def __init__(self, name: str = "http_client", config: Dict[str, Any] = None):
        """Initialize HTTP client.
        
        Args:
            name: Tool name
            config: Tool configuration
        """
        super().__init__(name, config)
        self.session: Optional[aiohttp.ClientSession] = None
        self.default_headers = {
            'User-Agent': 'MultiAgent-Flow/1.0.0',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }
        
        # Configuration
        self.timeout = self.config.get('timeout', 30)
        self.max_retries = self.config.get('max_retries', 3)
        self.retry_delay = self.config.get('retry_delay', 1.0)
        self.verify_ssl = self.config.get('verify_ssl', True)
        self.max_redirects = self.config.get('max_redirects', 10)
    
    async def _setup(self) -> None:
        """Setup HTTP session."""
        connector = aiohttp.TCPConnector(
            ssl=ssl.create_default_context() if self.verify_ssl else False,
            limit=100,
            limit_per_host=30,
            keepalive_timeout=30,
            enable_cleanup_closed=True
        )
        
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers=self.default_headers,
            max_redirects=self.max_redirects
        )
    
    async def _teardown(self) -> None:
        """Close HTTP session."""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def execute(
        self,
        method: str = "GET",
        url: str = None,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Union[Dict[str, Any], str, bytes]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        cookies: Optional[Dict[str, str]] = None,
        auth: Optional[tuple] = None,
        follow_redirects: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """Execute HTTP request.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            url: Request URL
            headers: Request headers
            params: URL parameters
            data: Request body data
            json_data: JSON data to send
            cookies: Request cookies
            auth: Basic auth tuple (username, password)
            follow_redirects: Whether to follow redirects
            **kwargs: Additional arguments
            
        Returns:
            Response data dictionary
        """
        if not url:
            raise ToolExecutionError(self.name, "URL is required")
        
        if not self.session:
            await self.initialize()
        
        # Prepare request parameters
        request_headers = self.default_headers.copy()
        if headers:
            request_headers.update(headers)
        
        # Handle authentication
        auth_header = None
        if auth:
            import base64
            credentials = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
            auth_header = {'Authorization': f'Basic {credentials}'}
            request_headers.update(auth_header)
        
        # Prepare request data
        request_data = None
        if json_data:
            request_data = json.dumps(json_data)
            request_headers['Content-Type'] = 'application/json'
        elif data:
            request_data = data
        
        # Execute request with retries
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                start_time = datetime.now()
                
                async with self.session.request(
                    method=method.upper(),
                    url=url,
                    headers=request_headers,
                    params=params,
                    data=request_data,
                    cookies=cookies,
                    allow_redirects=follow_redirects,
                    **kwargs
                ) as response:
                    end_time = datetime.now()
                    response_time = (end_time - start_time).total_seconds()
                    
                    # Read response content
                    content = await response.read()
                    text_content = content.decode('utf-8', errors='ignore')
                    
                    # Try to parse as JSON
                    json_content = None
                    try:
                        json_content = json.loads(text_content)
                    except (json.JSONDecodeError, ValueError):
                        pass
                    
                    # Build response
                    result = {
                        'status_code': response.status,
                        'headers': dict(response.headers),
                        'content': text_content,
                        'json': json_content,
                        'url': str(response.url),
                        'method': method.upper(),
                        'response_time': response_time,
                        'success': 200 <= response.status < 300,
                        'cookies': dict(response.cookies) if response.cookies else {},
                        'encoding': response.charset or 'utf-8',
                        'content_length': len(content),
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # Log request details
                    self.logger.info(
                        f"HTTP {method.upper()} {url} -> {response.status} "
                        f"({response_time:.3f}s, {len(content)} bytes)"
                    )
                    
                    return result
                    
            except Exception as e:
                last_error = e
                self.logger.warning(
                    f"HTTP request attempt {attempt + 1} failed: {str(e)}"
                )
                
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay * (attempt + 1))
                else:
                    break
        
        # All retries failed
        raise ToolExecutionError(
            self.name,
            f"HTTP request failed after {self.max_retries + 1} attempts",
            last_error
        )
    
    async def get(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send GET request."""
        return await self.execute(method="GET", url=url, **kwargs)
    
    async def post(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send POST request."""
        return await self.execute(method="POST", url=url, **kwargs)
    
    async def put(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send PUT request."""
        return await self.execute(method="PUT", url=url, **kwargs)
    
    async def delete(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send DELETE request."""
        return await self.execute(method="DELETE", url=url, **kwargs)
    
    async def patch(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send PATCH request."""
        return await self.execute(method="PATCH", url=url, **kwargs)
    
    async def head(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send HEAD request."""
        return await self.execute(method="HEAD", url=url, **kwargs)
    
    async def options(self, url: str, **kwargs) -> Dict[str, Any]:
        """Send OPTIONS request."""
        return await self.execute(method="OPTIONS", url=url, **kwargs)
    
    def is_valid_url(self, url: str) -> bool:
        """Check if URL is valid.
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is valid
        """
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    def build_url(self, base_url: str, path: str = "", params: Dict[str, Any] = None) -> str:
        """Build URL from components.
        
        Args:
            base_url: Base URL
            path: URL path
            params: URL parameters
            
        Returns:
            Complete URL
        """
        url = urljoin(base_url, path)
        
        if params:
            from urllib.parse import urlencode
            query_string = urlencode(params)
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}{query_string}"
        
        return url
    
    async def download_file(
        self,
        url: str,
        file_path: str,
        chunk_size: int = 8192,
        **kwargs
    ) -> Dict[str, Any]:
        """Download file from URL.
        
        Args:
            url: File URL
            file_path: Local file path to save
            chunk_size: Download chunk size
            **kwargs: Additional request parameters
            
        Returns:
            Download result
        """
        if not self.session:
            await self.initialize()
        
        start_time = datetime.now()
        total_size = 0
        
        try:
            async with self.session.get(url, **kwargs) as response:
                response.raise_for_status()
                
                with open(file_path, 'wb') as file:
                    async for chunk in response.content.iter_chunked(chunk_size):
                        file.write(chunk)
                        total_size += len(chunk)
                
                end_time = datetime.now()
                download_time = (end_time - start_time).total_seconds()
                
                return {
                    'success': True,
                    'file_path': file_path,
                    'file_size': total_size,
                    'download_time': download_time,
                    'download_speed': total_size / download_time if download_time > 0 else 0,
                    'url': url,
                    'status_code': response.status,
                    'content_type': response.headers.get('content-type', 'unknown'),
                    'timestamp': datetime.now().isoformat()
                }
                
        except Exception as e:
            raise ToolExecutionError(
                self.name,
                f"File download failed: {str(e)}",
                e
            )