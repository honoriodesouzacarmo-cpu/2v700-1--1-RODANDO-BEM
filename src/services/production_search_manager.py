#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARQV30 Enhanced v2.0 - Production Search Manager
Gerenciador de busca para produção com múltiplos provedores e fallbacks
"""

import os
import logging
import time
import requests
from typing import Dict, List, Optional, Any
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
import json
import random
from services.exa_client import exa_client

logger = logging.getLogger(__name__)

class ProductionSearchManager:
    """Gerenciador de busca para produção com sistema de fallback"""

    def __init__(self):
        """Inicializa o gerenciador de busca em produção"""
        self.logger = logging.getLogger(__name__)
        self.cache = {}
        
        # Headers padrão para requisições
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Inicializa estrutura de providers
        self.providers = {
            'tavily': {'enabled': True, 'error_count': 0, 'priority': 1, 'max_errors': 3},
            'exa': {'enabled': True, 'error_count': 0, 'priority': 2, 'max_errors': 3},
            'google': {'enabled': True, 'error_count': 0, 'priority': 3, 'max_errors': 3},
            'websailor': {'enabled': True, 'error_count': 0, 'priority': 4, 'max_errors': 3},
            'duckduckgo': {'enabled': True, 'error_count': 0, 'priority': 5, 'max_errors': 5}
        }

        # Inicializa clientes disponíveis
        try:
            from services.exa_client import exa_client
            self.exa_client = exa_client
        except ImportError:
            self.exa_client = None
            self.providers['exa']['enabled'] = False

        try:
            from services.google_search_client import GoogleSearchClient
            self.google_client = GoogleSearchClient()
        except ImportError:
            self.google_client = None
            self.providers['google']['enabled'] = False

        try:
            from services.alibaba_websailor import alibaba_websailor
            self.websailor_client = alibaba_websailor
        except ImportError:
            self.websailor_client = None
            self.providers['websailor']['enabled'] = False

        # Inicializa Tavily client
        try:
            from services.tavily_mcp_client import tavily_mcp_client
            self.tavily_client = tavily_mcp_client
        except ImportError:
            self.tavily_client = None
            self.providers['tavily']['enabled'] = False

        # Conta provedores disponíveis
        available_providers = []
        if self.tavily_client: available_providers.append("Tavily")
        if self.exa_client: available_providers.append("Exa")
        if self.google_client: available_providers.append("Google")
        if self.websailor_client: available_providers.append("WebSailor")
        available_providers.append("DuckDuckGo")  # Sempre disponível

        self.logger.info(f"Production Search Manager inicializado com {len(available_providers)} provedores")

    def search_with_fallback(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """Busca com fallback automático entre provedores incluindo Tavily"""

        # Verifica cache primeiro
        cache_key = f"search_{hash(query)}_{max_results}"
        if cache_key in self.cache:
            cache_data = self.cache[cache_key]
            if time.time() - cache_data['timestamp'] < 3600:  # Cache por 1 hora
                self.logger.info("🔄 Resultado do cache para: " + query)
                return cache_data['results']

        # Ordem de prioridade dos provedores - Tavily primeiro para dados mais ricos
        providers = ['tavily', 'exa', 'google', 'websailor', 'duckduckgo']

        for provider in providers:
            try:
                self.logger.info(f"🔍 Buscando com {provider}: {query}")

                results = []
                
                if provider == 'tavily' and hasattr(self, 'tavily_client') and self.tavily_client:
                    try:
                        tavily_result = self.tavily_client.search_comprehensive(query, max_results=max_results)
                        if tavily_result.get('status') in ['success', 'fallback_success']:
                            results = self._convert_tavily_results(tavily_result.get('results', []))
                            if tavily_result.get('status') == 'fallback_success':
                                self.logger.info(f"✅ Tavily fallback: {len(results)} resultados")
                        elif 'error' in tavily_result:
                            self.logger.warning(f"⚠️ Tavily API error: {tavily_result['error']}")
                            results = []
                        else:
                            results = []
                    except Exception as e:
                        self.logger.warning(f"⚠️ Tavily exception: {e}")
                        results = []
                        
                elif provider == 'exa' and self.exa_client:
                    try:
                        exa_result = self.exa_client.search(query, num_results=max_results)
                        if exa_result and exa_result.get('results'):
                            results = self._convert_exa_results(exa_result['results'])
                    except Exception as e:
                        self.logger.warning(f"⚠️ Exa error: {e}")
                        results = []
                        
                elif provider == 'google' and self.google_client:
                    try:
                        results = self.google_client.search(query, num=max_results)
                    except Exception as e:
                        self.logger.warning(f"⚠️ Google error: {e}")
                        results = []
                        
                elif provider == 'websailor' and self.websailor_client:
                    try:
                        websailor_result = self.websailor_client.navigate_and_research_deep(query, {}, max_pages=max_results)
                        if websailor_result and websailor_result.get('conteudo_consolidado'):
                            results = self._convert_websailor_results(websailor_result)
                    except Exception as e:
                        self.logger.warning(f"⚠️ WebSailor error: {e}")
                        results = []
                        
                elif provider == 'duckduckgo':
                    try:
                        results = self._search_duckduckgo(query, max_results)
                    except Exception as e:
                        self.logger.warning(f"⚠️ DuckDuckGo error: {e}")
                        results = []
                else:
                    continue

                if results:
                    self.logger.info(f"✅ {provider}: {len(results)} resultados")

                    # Salva no cache
                    self.cache[cache_key] = {
                        'results': results,
                        'timestamp': time.time(),
                        'provider': provider
                    }

                    return results

            except Exception as e:
                self.logger.warning(f"⚠️ Falha em {provider}: {str(e)}")
                continue

        self.logger.error("❌ Todos os provedores de busca falharam")
        return []

    def search_social_media_enhanced(self, query: str, max_results: int = 15) -> Dict[str, Any]:
        """Busca específica em redes sociais usando múltiplos provedores"""
        try:
            all_social_results = {
                'twitter': [],
                'instagram': [],
                'facebook': [],
                'linkedin': [],
                'tiktok': [],
                'youtube': [],
                'other': []
            }
            
            # Busca com múltiplas estratégias
            search_strategies = [
                f"{query} site:twitter.com OR site:x.com",
                f"{query} site:instagram.com",
                f"{query} site:linkedin.com",
                f"{query} site:facebook.com",
                f"{query} site:youtube.com",
                f"{query} redes sociais opinião",
                f"{query} social media discussion"
            ]
            
            total_found = 0
            
            for strategy_query in search_strategies:
                try:
                    # Usa busca geral com fallback
                    results = self.search_with_fallback(strategy_query, max_results=5)
                    
                    for result in results:
                        url = result.get('url', '').lower()
                        
                        if 'twitter.com' in url or 'x.com' in url:
                            all_social_results['twitter'].append(result)
                        elif 'instagram.com' in url:
                            all_social_results['instagram'].append(result)
                        elif 'facebook.com' in url:
                            all_social_results['facebook'].append(result)
                        elif 'linkedin.com' in url:
                            all_social_results['linkedin'].append(result)
                        elif 'tiktok.com' in url:
                            all_social_results['tiktok'].append(result)
                        elif 'youtube.com' in url:
                            all_social_results['youtube'].append(result)
                        else:
                            # Verifica se é conteúdo social mesmo sem ser das plataformas principais
                            if any(word in result.get('title', '').lower() + result.get('snippet', '').lower() 
                                  for word in ['social', 'opinião', 'review', 'experiência', 'depoimento']):
                                all_social_results['other'].append(result)
                        
                        total_found += 1
                        
                except Exception as e:
                    self.logger.warning(f"⚠️ Estratégia falhou '{strategy_query}': {e}")
                    continue
            
            # Remove duplicatas por URL
            for platform in all_social_results:
                seen_urls = set()
                unique_results = []
                for result in all_social_results[platform]:
                    url = result.get('url', '')
                    if url not in seen_urls:
                        seen_urls.add(url)
                        unique_results.append(result)
                all_social_results[platform] = unique_results
            
            self.logger.info(f"✅ Busca social robusta: {total_found} resultados totais")
            
            return {
                "query": query,
                "results": all_social_results,
                "total": total_found,
                "source": "multi_strategy_social",
                "status": "success",
                "platforms_found": [k for k, v in all_social_results.items() if v]
            }
            
        except Exception as e:
            self.logger.error(f"❌ Erro na busca social robusta: {e}")
            return {
                "error": str(e), 
                "results": {
                    'twitter': [], 'instagram': [], 'facebook': [], 
                    'linkedin': [], 'tiktok': [], 'youtube': [], 'other': []
                },
                "status": "error"
            }

    def search_youtube_enhanced(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """Busca específica no YouTube usando Tavily com fallback para Exa"""
        try:
            # Tenta Tavily primeiro
            if hasattr(self, 'tavily_client') and self.tavily_client:
                self.logger.info(f"🎥 Buscando YouTube com Tavily para: {query}")
                result = self.tavily_client.search_youtube_content(query)
                if result and not result.get('error'):
                    return result
                else:
                    self.logger.warning("⚠️ Tavily falhou, tentando Exa...")
            
            # Fallback para Exa
            if self.exa_client and self.exa_client.is_available():
                self.logger.info(f"🎥 Fallback: Buscando YouTube com Exa para: {query}")
                
                exa_result = self.exa_client.search(
                    query=f"{query} site:youtube.com",
                    num_results=max_results,
                    include_domains=["youtube.com"],
                    use_autoprompt=True,
                    type="neural"
                )
                
                if exa_result and exa_result.get('results'):
                    processed_results = []
                    for result in exa_result['results']:
                        processed_result = {
                            'title': result.get('title', ''),
                            'url': result.get('url', ''),
                            'content': result.get('text', ''),
                            'published_date': result.get('publishedDate', ''),
                            'score': result.get('score', 0),
                            'video_id': self._extract_youtube_id(result.get('url', '')),
                            'channel': self._extract_channel_from_title(result.get('title', ''))
                        }
                        processed_results.append(processed_result)
                    
                    return {
                        "query": query,
                        "results": processed_results,
                        "total": len(processed_results),
                        "source": "exa_fallback",
                        "status": "success"
                    }
            
            self.logger.warning("⚠️ Nenhum provedor disponível para busca YouTube")
            return {"error": "Nenhum provedor disponível", "results": []}
            
        except Exception as e:
            self.logger.error(f"❌ Erro na busca YouTube: {e}")
            return {"error": str(e), "results": []}

    def _convert_tavily_results(self, tavily_results: List[Dict]) -> List[Dict[str, Any]]:
        """Converte resultados do Tavily para formato padrão"""
        converted = []
        for result in tavily_results:
            converted_result = {
                'title': result.get('title', ''),
                'url': result.get('url', ''),
                'snippet': result.get('content', '')[:300] + '...' if result.get('content') else '',
                'source': 'tavily',
                'score': result.get('score', 0),
                'published_date': result.get('published_date', ''),
                'raw_content': result.get('content', '')
            }
            converted.append(converted_result)
        return converted

    def _get_provider_order(self) -> List[str]:
        """Retorna provedores ordenados por prioridade"""
        available_providers = [
            (name, provider) for name, provider in self.providers.items()
            if self._is_provider_available(name)
        ]

        # Ordena por prioridade e número de erros
        available_providers.sort(key=lambda x: (x[1]['priority'], x[1]['error_count']))

        return [name for name, _ in available_providers]

    def _is_provider_available(self, provider_name: str) -> bool:
        """Verifica se provedor está disponível"""
        provider = self.providers.get(provider_name, {})
        return (provider.get('enabled', False) and 
                provider.get('error_count', 0) < 3 and
                provider.get('api_key') is not None)

    def reset_provider_errors(self, provider_name: str):
        """Reset contador de erros de um provedor"""
        if provider_name in self.providers:
            self.providers[provider_name]['error_count'] = 0
            self.logger.info(f"✅ Erros resetados para provedor: {provider_name}")

    def get_provider_status(self) -> Dict[str, Any]:
        """Retorna status de todos os provedores"""
        status = {}
        for name, provider in self.providers.items():
            status[name] = {
                'enabled': provider.get('enabled', False),
                'available': self._is_provider_available(name),
                'error_count': provider.get('error_count', 0),
                'priority': provider.get('priority', 999)
            }
        return status

    def _record_provider_error(self, provider_name: str):
        """Registra erro do provedor"""
        if provider_name in self.providers:
            self.providers[provider_name]['error_count'] += 1
            if self.providers[provider_name]['error_count'] >= self.providers[provider_name]['max_errors']:
                self.providers[provider_name]['enabled'] = False
                self.logger.warning(f"⚠️ Provedor {provider_name} desabilitado temporariamente")

    def _search_google(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Busca usando Google Custom Search API"""
        provider = self.providers['google']

        params = {
            'key': provider['api_key'],
            'cx': provider['cse_id'],
            'q': query,
            'num': min(max_results, 10),
            'lr': 'lang_pt',
            'gl': 'br',
            'safe': 'off'
        }

        response = requests.get(
            provider['base_url'],
            params=params,
            headers=self.headers,
            timeout=15
        )

        if response.status_code == 200:
            data = response.json()
            results = []

            for item in data.get('items', []):
                results.append({
                    'title': item.get('title', ''),
                    'url': item.get('link', ''),
                    'snippet': item.get('snippet', ''),
                    'source': 'google'
                })

            return results
        else:
            raise Exception(f"Google API retornou status {response.status_code}")

    def _search_serper(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Busca usando Serper API"""
        provider = self.providers['serper']

        headers = {
            **self.headers,
            'X-API-KEY': provider['api_key'],
            'Content-Type': 'application/json'
        }

        payload = {
            'q': query,
            'gl': 'br',
            'hl': 'pt',
            'num': max_results
        }

        response = requests.post(
            provider['base_url'],
            json=payload,
            headers=headers,
            timeout=15
        )

        if response.status_code == 200:
            data = response.json()
            results = []

            for item in data.get('organic', []):
                results.append({
                    'title': item.get('title', ''),
                    'url': item.get('link', ''),
                    'snippet': item.get('snippet', ''),
                    'source': 'serper'
                })

            return results
        else:
            raise Exception(f"Serper API retornou status {response.status_code}")

    def _search_bing(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Busca usando Bing (scraping)"""
        search_url = f"{self.providers['bing']['base_url']}?q={quote_plus(query)}&cc=br&setlang=pt-br&count={max_results}"

        response = requests.get(search_url, headers=self.headers, timeout=15)

        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            results = []

            result_items = soup.find_all('li', class_='b_algo')

            for item in result_items[:max_results]:
                title_elem = item.find('h2')
                if title_elem:
                    link_elem = title_elem.find('a')
                    if link_elem:
                        title = title_elem.get_text(strip=True)
                        url = link_elem.get('href', '')

                        snippet_elem = item.find('p')
                        snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""

                        if url and title and url.startswith('http'):
                            results.append({
                                'title': title,
                                'url': url,
                                'snippet': snippet,
                                'source': 'bing'
                            })

            return results
        else:
            raise Exception(f"Bing retornou status {response.status_code}")

    # MÉTODO _search_duckduckgo REMOVIDO CONFORME PLANO DE OTIMIZAÇÃO
    # DuckDuckGo foi removido para melhorar performance e qualidade dos resultados

    def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Busca usando DuckDuckGo como fallback"""
        try:
            import requests
            from bs4 import BeautifulSoup
            import time
            import random
            
            # URL do DuckDuckGo
            search_url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            time.sleep(random.uniform(1.0, 3.0))  # Rate limiting
            
            response = requests.get(search_url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                results = []
                
                # Busca por resultados do DuckDuckGo
                result_items = soup.find_all('div', class_='result')[:max_results]
                
                for item in result_items:
                    title_elem = item.find('h2')
                    if title_elem and title_elem.find('a'):
                        title = title_elem.get_text(strip=True)
                        url = title_elem.find('a').get('href', '')
                        
                        snippet_elem = item.find('div', class_='result__snippet')
                        snippet = snippet_elem.get_text(strip=True) if snippet_elem else ""
                        
                        if url and title:
                            results.append({
                                'title': title,
                                'url': url,
                                'snippet': snippet,
                                'source': 'duckduckgo'
                            })
                
                return results
            else:
                return []
                
        except Exception as e:
            self.logger.error(f"❌ Erro no DuckDuckGo: {str(e)}")
            return []

    def get_provider_status(self) -> Dict[str, Any]:
        """Retorna status de todos os provedores"""
        status = {}

        for name, provider in self.providers.items():
            status[name] = {
                'enabled': provider['enabled'],
                'available': self._is_provider_available(name),
                'priority': provider['priority'],
                'error_count': provider['error_count'],
                'max_errors': provider['max_errors']
            }

        return status

    def reset_provider_errors(self, provider_name: str = None):
        """Reset contadores de erro dos provedores"""
        if provider_name:
            if provider_name in self.providers:
                self.providers[provider_name]['error_count'] = 0
                logger.info(f"🔄 Reset erros do provedor: {provider_name}")
        else:
            for provider in self.providers.values():
                provider['error_count'] = 0
            logger.info("🔄 Reset erros de todos os provedores")

    def clear_cache(self):
        """Limpa cache de busca"""
        self.cache = {}
        logger.info("🧹 Cache de busca limpo")
    
    def _extract_youtube_id(self, url: str) -> str:
        """Extrai ID do vídeo do YouTube da URL"""
        try:
            import re
            patterns = [
                r'youtube\.com/watch\?v=([^&]+)',
                r'youtu\.be/([^?]+)',
                r'youtube\.com/embed/([^?]+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
            return ""
        except:
            return ""
    
    def _extract_channel_from_title(self, title: str) -> str:
        """Extrai nome do canal do título do YouTube"""
        try:
            # Procura por padrões comuns nos títulos do YouTube
            if ' - ' in title:
                parts = title.split(' - ')
                if len(parts) > 1:
                    return parts[-1].strip()
            elif ' | ' in title:
                parts = title.split(' | ')
                if len(parts) > 1:
                    return parts[-1].strip()
            return ""
        except:
            return ""

    def test_provider(self, provider_name: str) -> bool:
        """Testa um provedor específico"""
        if provider_name not in self.providers:
            return False

        try:
            # Assuming test_query and max_results are defined or passed if needed
            # For simplicity, using hardcoded values here if they are not part of the method signature
            test_query = "teste mercado digital Brasil"
            max_results_for_test = 3

            if provider_name == 'exa':
                # Ensure exa_client is available and has a search method
                if self.exa_client:
                    results = self.exa_client.search(test_query, num_results=max_results_for_test)
                    return len(results) > 0
                else:
                    return False
            elif provider_name == 'google':
                results = self._search_google(test_query, max_results_for_test)
            elif provider_name == 'serper':
                results = self._search_serper(test_query, max_results_for_test)
            elif provider_name == 'bing':
                results = self._search_bing(test_query, max_results_for_test)
            else:
                return False

            return len(results) > 0

        except Exception as e:
            logger.error(f"❌ Teste do provedor {provider_name} falhou: {e}")
            return False

    def _search_exa(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Busca usando Exa Neural Search"""
        try:
            # Melhora query para mercado brasileiro
            enhanced_query = self._enhance_query_for_brazil(query)

            # Domínios brasileiros preferenciais
            include_domains = [
                "g1.globo.com", "exame.com", "valor.globo.com", "estadao.com.br",
                "folha.uol.com.br", "canaltech.com.br", "infomoney.com.br"
            ]

            exa_response = exa_client.search(
                query=enhanced_query,
                num_results=max_results,
                include_domains=include_domains,
                start_published_date="2023-01-01",
                use_autoprompt=True,
                type="neural"
            )

            if not exa_response or 'results' not in exa_response:
                raise Exception("Exa não retornou resultados válidos")

            results = []
            for item in exa_response['results']:
                results.append({
                    'title': item.get('title', ''),
                    'url': item.get('url', ''),
                    'snippet': item.get('text', '')[:300],
                    'source': 'exa',
                    'score': item.get('score', 0),
                    'published_date': item.get('publishedDate', ''),
                    'exa_id': item.get('id', '')
                })

            logger.info(f"✅ Exa Neural Search: {len(results)} resultados")
            return results

        except Exception as e:
            if "quota" in str(e).lower() or "limit" in str(e).lower():
                logger.warning(f"⚠️ Exa atingiu limite: {str(e)}")
            raise e

    def _convert_exa_results(self, exa_results: List[Dict]) -> List[Dict[str, Any]]:
        """Converte resultados do Exa para formato padrão"""
        converted = []
        for result in exa_results:
            converted_result = {
                'title': result.get('title', ''),
                'url': result.get('url', ''),
                'snippet': result.get('text', '')[:300] + '...' if result.get('text') else '',
                'source': 'exa',
                'score': result.get('score', 0),
                'published_date': result.get('publishedDate', ''),
                'raw_content': result.get('text', '')
            }
            converted.append(converted_result)
        return converted

    def _convert_websailor_results(self, websailor_result: Dict) -> List[Dict[str, Any]]:
        """Converte resultados do WebSailor para formato padrão"""
        converted = []
        conteudo = websailor_result.get('conteudo_consolidado', {})
        fontes = conteudo.get('fontes_detalhadas', [])
        
        for fonte in fontes:
            converted_result = {
                'title': fonte.get('title', ''),
                'url': fonte.get('url', ''),
                'snippet': f"Qualidade: {fonte.get('quality_score', 0)} - {fonte.get('search_engine', '')}",
                'source': 'websailor',
                'score': fonte.get('quality_score', 0) / 100,
                'published_date': '',
                'raw_content': ''
            }
            converted.append(converted_result)
        return converted

    def _enhance_query_for_brazil(self, query: str) -> str:
        """Melhora query para pesquisa no Brasil"""
        enhanced_query = query
        query_lower = query.lower()

        # Adiciona termos brasileiros se não estiverem presentes
        if not any(term in query_lower for term in ["brasil", "brasileiro", "br"]):
            enhanced_query += " Brasil"

        # Adiciona ano atual se não estiver presente
        if not any(year in query for year in ["2024", "2025"]):
            enhanced_query += " 2024"

        return enhanced_query.strip()

# Instância global
production_search_manager = ProductionSearchManager()