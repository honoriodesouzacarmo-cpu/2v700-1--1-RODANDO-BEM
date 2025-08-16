#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARQV30 Enhanced v2.0 - AI Manager com Sistema de Fallback
Gerenciador inteligente de múltiplas IAs com fallback automático
"""

import os
import logging
import time
import json
from typing import Dict, List, Optional, Any
import requests

# Imports condicionais para os clientes de IA
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    from services.groq_client import groq_client
    HAS_GROQ_CLIENT = True
except ImportError:
    HAS_GROQ_CLIENT = False

logger = logging.getLogger(__name__)

class AIManager:
    """Gerenciador de IAs com sistema de fallback automático"""

    def __init__(self):
        """Inicializa o gerenciador de IA"""
        self.logger = logging.getLogger(__name__)

        # Ordem de prioridade: DeepSeek -> Groq -> Gemini -> Ollama
        self.providers = {
            'deepseek': {'enabled': True, 'priority': 1, 'available': False, 'consecutive_failures': 0, 'max_errors': 3},
            'groq': {'enabled': True, 'priority': 2, 'available': False, 'consecutive_failures': 0, 'max_errors': 3},
            'gemini': {'enabled': True, 'priority': 3, 'available': False, 'consecutive_failures': 0, 'max_errors': 3},
            'ollama': {'enabled': True, 'priority': 4, 'available': False, 'consecutive_failures': 0, 'max_errors': 3}
        }
        self.primary_provider = None
        self.consecutive_failures = 0 # Contador de falhas consecutivas do próprio manager
        self.initialize_providers()
        available_count = len([p for p in self.providers.values() if p['available']])
        logger.info(f"🤖 AI Manager inicializado com {available_count} provedores disponíveis.")

    def initialize_providers(self):
        """Inicializa todos os provedores de IA com base nas chaves de API disponíveis."""

        # Inicializa clientes disponíveis
        self._initialize_deepseek()
        self._initialize_groq()
        self._initialize_gemini()
        self._initialize_ollama()

        # Define o provedor primário (prioridade: DeepSeek > Groq > Gemini > Ollama)
        if self.providers['deepseek']['available']:
            self.primary_provider = 'deepseek'
            logger.info("✅ Provedor primário definido: DeepSeek")
        elif self.providers['groq']['available']:
            self.primary_provider = 'groq'
            logger.info("✅ Provedor primário definido: Groq")
        elif self.providers['gemini']['available']:
            self.primary_provider = 'gemini'
            logger.info("✅ Provedor primário definido: Gemini")
        elif self.providers['ollama']['available']:
            self.primary_provider = 'ollama'
            logger.info("✅ Provedor primário definido: Ollama")
        else:
            logger.error("❌ Nenhum provedor de IA disponível!")
            self.primary_provider = None

    def _initialize_deepseek(self):
        """Inicializa cliente DeepSeek"""
        try:
            from services.deepseek_client import deepseek_client
            if deepseek_client and deepseek_client.is_available():
                self.deepseek_client = deepseek_client
                self.providers['deepseek']['available'] = True
                self.logger.info("✅ DeepSeek client inicializado")
            else:
                self.logger.warning("⚠️ DeepSeek client não disponível")
        except Exception as e:
            self.logger.error(f"❌ Erro ao inicializar DeepSeek: {e}")
            self.providers['deepseek']['available'] = False

    def _initialize_gemini(self):
        """Inicializa cliente Gemini"""
        try:
            from services.gemini_client import gemini_client
            if gemini_client and gemini_client.test_connection():
                self.gemini_client = gemini_client
                self.providers['gemini']['available'] = True
                self.logger.info("✅ Gemini client inicializado e testado")
            else:
                self.logger.warning("⚠️ Gemini client não disponível ou falha no teste")
        except Exception as e:
            self.logger.error(f"❌ Erro ao inicializar Gemini: {e}")
            self.providers['gemini']['available'] = False

    def _initialize_groq(self):
        """Inicializa cliente Groq"""
        try:
            if HAS_GROQ_CLIENT and groq_client and groq_client.is_enabled():
                self.providers['groq']['client'] = groq_client
                self.providers['groq']['available'] = True
                logger.info("✅ Groq (llama3-70b-8192) inicializado com sucesso")
            else:
                logger.info("ℹ️ Groq client não configurado")
        except Exception as e:
            logger.info(f"ℹ️ Groq não disponível: {str(e)}")

    def _initialize_ollama(self):
        """Inicializa cliente Ollama"""
        try:
            from services.ollama_client import ollama_client
            if ollama_client and ollama_client.ping():
                self.ollama_client = ollama_client
                self.providers['ollama']['available'] = True
                self.logger.info("✅ Ollama client inicializado e testado")
            else:
                self.logger.warning("⚠️ Ollama client não disponível ou falha no teste")
        except Exception as e:
            self.logger.error(f"❌ Erro ao inicializar Ollama: {e}")
            self.providers['ollama']['available'] = False


    def get_best_provider(self) -> Optional[str]:
        """Retorna o melhor provedor disponível com base na prioridade e contagem de erros."""
        current_time = time.time()

        # Primeiro, tenta reabilitar provedores que podem ter se recuperado
        for name, provider in self.providers.items():
            if (not provider['available'] and
                provider.get('last_success') and
                current_time - provider['last_success'] > 300):  # 5 minutos
                logger.info(f"🔄 Tentando reabilitar provedor {name} após cooldown")
                provider['error_count'] = 0
                provider['consecutive_failures'] = 0
                if name == 'deepseek':
                    provider['available'] = True
                elif name == 'groq':
                    provider['available'] = True
                elif name == 'gemini':
                    provider['available'] = True
                elif name == 'ollama':
                    provider['available'] = True

        available_providers = [
            (name, provider) for name, provider in self.providers.items()
            if provider['available'] and provider['consecutive_failures'] < provider.get('max_errors', 2)
        ]

        if not available_providers:
            logger.warning("🔄 Nenhum provedor saudável disponível. Resetando contadores.")
            for provider in self.providers.values():
                provider['error_count'] = 0
                provider['consecutive_failures'] = 0
            available_providers = [(name, p) for name, p in self.providers.items() if p['available']]

        if available_providers:
            # Ordena por prioridade e falhas consecutivas
            available_providers.sort(key=lambda x: (x[1]['priority'], x[1]['consecutive_failures']))
            return available_providers[0][0]

        return None

    def generate_analysis(self, prompt: str, max_tokens: int = 4000) -> str:
        """Gera análise usando o modelo disponível com fallback automático"""

        consecutive_failures = 0
        max_failures = 3

        # Tenta com DeepSeek primeiro
        if self.deepseek_client and consecutive_failures < max_failures:
            try:
                result = self.deepseek_client.generate_analysis(prompt, max_tokens)
                if result and len(result.strip()) > 50:
                    self._record_success('deepseek')
                    return result
                else:
                    consecutive_failures += 1
                    self._record_failure('deepseek', "Resposta muito curta")
                    logger.warning(f"⚠️ DeepSeek retornou resposta muito curta, tentando Groq... ({consecutive_failures}/{max_failures})")
            except Exception as e:
                consecutive_failures += 1
                self._record_failure('deepseek', str(e))
                logger.warning(f"⚠️ DeepSeek falhou: {e}, tentando Groq... ({consecutive_failures}/{max_failures})")

        # Fallback para Groq
        if self.providers['groq']['available'] and consecutive_failures < max_failures:
            try:
                result = self.groq_client.generate_analysis(prompt, max_tokens)
                if result and len(result.strip()) > 50:
                    self._record_success('groq')
                    return result
                else:
                    consecutive_failures += 1
                    self._record_failure('groq', "Resposta muito curta")
                    logger.warning(f"⚠️ Groq retornou resposta muito curta, tentando Gemini... ({consecutive_failures}/{max_failures})")
            except Exception as e:
                consecutive_failures += 1
                self._record_failure('groq', str(e))
                logger.warning(f"⚠️ Groq falhou: {e}, tentando Gemini... ({consecutive_failures}/{max_failures})")

        # Fallback para Gemini
        if self.gemini_client and consecutive_failures < max_failures:
            try:
                result = self.gemini_client.generate_analysis(prompt, max_tokens)
                if result and len(result.strip()) > 50:
                    self._record_success('gemini')
                    return result
                else:
                    consecutive_failures += 1
                    self._record_failure('gemini', "Resposta muito curta")
                    logger.warning(f"⚠️ Gemini retornou resposta muito curta ({consecutive_failures}/{max_failures})")
            except Exception as e:
                consecutive_failures += 1
                self._record_failure('gemini', str(e))
                logger.warning(f"⚠️ Gemini falhou: {e} ({consecutive_failures}/{max_failures})")

        # Se chegou aqui, gera resposta estruturada padrão
        if consecutive_failures >= max_failures:
            logger.warning("⚠️ Muitas falhas consecutivas, gerando resposta estruturada")
            return self._generate_structured_fallback_response(prompt)

        # Se todos falharam, retorna resposta estruturada
        logger.error("❌ Todos os modelos de IA falharam, gerando resposta estruturada")
        return self._generate_structured_fallback_response(prompt)


    def generate_analysis(self, prompt: str, max_tokens: int = 4000, provider: Optional[str] = None) -> Optional[str]:
        """Gera análise usando um provedor específico ou o melhor disponível com fallback."""

        start_time = time.time()

        # Se um provedor específico for solicitado
        if provider:
            if self.providers.get(provider) and self.providers[provider]['available']:
                logger.info(f"🤖 Usando provedor solicitado: {provider.upper()}")
                try:
                    result = self._call_provider(provider, prompt, max_tokens)
                    if result:
                        self._record_success(provider)
                        return result
                    else:
                        raise Exception("Resposta vazia")
                except Exception as e:
                    error_msg = str(e)
                    logger.error(f"❌ Provedor solicitado {provider.upper()} falhou: {error_msg}")
                    self._record_failure(provider, error_msg)
                    # Tenta fallback apenas se o provedor solicitado falhar e não for o único
                    if self.get_best_provider() is not None and self.get_best_provider() != provider:
                        logger.info(f"🔄 Tentando fallback para o provedor solicitado {provider.upper()} falhou.")
                        return self._try_fallback(prompt, max_tokens, exclude=[provider])
                    else:
                        return None # Não tenta fallback se um provedor específico foi pedido e falhou, ou se é o único
            else:
                logger.error(f"❌ Provedor solicitado '{provider}' não está disponível.")
                return None

        # Lógica de fallback padrão
        provider_name = self.get_best_provider()
        if not provider_name:
            raise Exception("❌ NENHUM PROVEDOR DE IA DISPONÍVEL: Configure pelo menos uma API de IA (DeepSeek, Groq, Gemini ou Ollama)")

        try:
            result = self._call_provider(provider_name, prompt, max_tokens)
            if result:
                self._record_success(provider_name)
                return result
            else:
                raise Exception("Resposta vazia do provedor")
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Erro no provedor {provider_name}: {error_msg}")
            self._record_failure(provider_name, error_msg)
            return self._try_fallback(prompt, max_tokens, exclude=[provider_name])

    def generate_parallel_analysis(self, prompts: List[Dict[str, Any]], max_tokens: int = 8192) -> Dict[str, Any]:
        """Gera múltiplas análises em paralelo usando diferentes provedores"""

        from concurrent.futures import ThreadPoolExecutor, as_completed

        results = {}

        with ThreadPoolExecutor(max_workers=len(prompts)) as executor:
            future_to_prompt = {}

            for prompt_data in prompts:
                prompt_id = prompt_data['id']
                prompt_text = prompt_data['prompt']
                preferred_provider = prompt_data.get('provider')

                future = executor.submit(
                    self.generate_analysis,
                    prompt_text,
                    max_tokens,
                    preferred_provider
                )
                future_to_prompt[future] = prompt_id

            # Coleta resultados
            for future in as_completed(future_to_prompt, timeout=600):
                prompt_id = future_to_prompt[future]
                try:
                    result = future.result()
                    results[prompt_id] = {
                        'success': bool(result),
                        'content': result,
                        'error': None
                    }
                except Exception as e:
                    results[prompt_id] = {
                        'success': False,
                        'content': None,
                        'error': str(e)
                    }

        return results

    def _record_success(self, provider_name: str):
        """Registra sucesso do provedor"""
        if provider_name in self.providers:
            self.providers[provider_name]['consecutive_failures'] = 0
            self.providers[provider_name]['last_success'] = time.time()
            logger.info(f"✅ Sucesso registrado para {provider_name}")

    def _record_failure(self, provider_name: str, error_msg: str):
        """Registra falha do provedor"""
        if provider_name in self.providers:
            self.providers[provider_name]['error_count'] += 1
            self.providers[provider_name]['consecutive_failures'] += 1

            # Desabilita temporariamente se muitas falhas consecutivas
            if self.providers[provider_name]['consecutive_failures'] >= self.providers[provider_name]['max_errors']:
                warning_message = f"⚠️ Desabilitando {provider_name} temporariamente após {self.providers[provider_name]['consecutive_failures']} falhas consecutivas"
                logger.warning(warning_message)
                self.providers[provider_name]['available'] = False
                self.providers[provider_name]['last_failure'] = time.time() # Registrar tempo da última falha para cooldown

            logger.error(f"❌ Falha registrada para {provider_name}: {error_msg}")

    def _call_provider(self, provider_name: str, prompt: str, max_tokens: int) -> Optional[str]:
        """Chama a função de geração do provedor especificado."""
        if provider_name == 'deepseek':
            return self._generate_with_deepseek(prompt, max_tokens)
        elif provider_name == 'gemini':
            return self._generate_with_gemini(prompt, max_tokens)
        elif provider_name == 'groq':
            return self._generate_with_groq(prompt, max_tokens)
        elif provider_name == 'ollama':
            return self._generate_with_ollama(prompt, max_tokens)
        return None

    def _generate_with_deepseek(self, prompt: str, max_tokens: int) -> Optional[str]:
        """Gera conteúdo usando DeepSeek."""
        # Assumindo que deepseek_client tem um método generate_text
        response = self.deepseek_client.generate_text(
            prompt,
            max_tokens=min(max_tokens, 8192),
            temperature=0.8
        )
        if response:
            logger.info(f"✅ DeepSeek gerou {len(response)} caracteres")
            return response
        raise Exception("Resposta vazia do DeepSeek")

    def _generate_with_gemini(self, prompt: str, max_tokens: int) -> Optional[str]:
        """Gera conteúdo usando Gemini."""
        # Usando o método existente que já faz a análise detalhada
        response_data = self.gemini_client.generate_ultra_detailed_analysis(
            {'prompt': prompt}, None, None, "ANÁLISE GERAL"
        )
        if response_data and response_data.get('metadata_gemini'):
            content = self._extract_content_from_gemini_response(response_data)
            if content:
                logger.info(f"✅ Gemini gerou {len(content)} caracteres")
                return content
        raise Exception("Resposta vazia ou inválida do Gemini")

    def _generate_with_groq(self, prompt: str, max_tokens: int) -> Optional[str]:
        """Gera conteúdo usando Groq."""
        client = self.providers['groq']['client']
        content = client.generate(prompt, max_tokens=min(max_tokens, 8192))
        if content:
            logger.info(f"✅ Groq gerou {len(content)} caracteres")
            return content
        raise Exception("Resposta vazia do Groq")

    def _generate_with_ollama(self, prompt: str, max_tokens: int) -> Optional[str]:
        """Gera conteúdo usando Ollama."""
        content = self.ollama_client.generate_text(prompt, max_tokens=min(max_tokens, 4096))
        if content:
            logger.info(f"✅ Ollama gerou {len(content)} caracteres")
            return content
        raise Exception("Resposta vazia do Ollama")

    def _extract_content_from_gemini_response(self, response: Dict[str, Any]) -> str:
        """Extrai o conteúdo principal da resposta do Gemini."""
        # Adapte esta lógica conforme a estrutura real da resposta do Gemini
        # Por enquanto, assume que o conteúdo está em 'metadata_gemini' ou similar
        if response and 'metadata_gemini' in response and 'content' in response['metadata_gemini']:
            return response['metadata_gemini']['content']
        elif response and 'response' in response and 'text' in response['response']: # Caso a resposta seja um texto direto
            return response['response']['text']
        return ""

    def reset_provider_errors(self, provider_name: str = None):
        """Reset contadores de erro dos provedores"""
        if provider_name:
            if provider_name in self.providers:
                self.providers[provider_name]['error_count'] = 0
                self.providers[provider_name]['consecutive_failures'] = 0
                self.providers[provider_name]['available'] = True
                logger.info(f"🔄 Reset erros do provedor: {provider_name}")
        else:
            for provider in self.providers.values():
                provider['error_count'] = 0
                provider['consecutive_failures'] = 0
                if provider.get('client') or provider.get('enabled'):  # Só reabilita se tem cliente configurado ou está habilitado
                    provider['available'] = True
            logger.info("🔄 Reset erros de todos os provedores")

    def _try_fallback(self, prompt: str, max_tokens: int, exclude: List[str]) -> Optional[str]:
        """Tenta usar o próximo provedor disponível como fallback."""
        logger.info(f"🔄 Acionando fallback, excluindo: {', '.join(exclude)}")

        # Ordena provedores por prioridade, excluindo os que já falharam
        available_providers = [
            (name, provider) for name, provider in self.providers.items()
            if (provider['available'] and
                name not in exclude and
                provider['consecutive_failures'] < provider.get('max_errors', 2))
        ]

        if not available_providers:
            logger.critical("❌ Todos os provedores de fallback falharam.")
            return None

        # Ordena por prioridade
        available_providers.sort(key=lambda x: (x[1]['priority'], x[1]['consecutive_failures']))
        next_provider = available_providers[0][0]

        logger.info(f"🔄 Tentando fallback para: {next_provider.upper()}")

        try:
            result = self._call_provider(next_provider, prompt, max_tokens)
            if result:
                self._record_success(next_provider)
                return result
            else:
                raise Exception("Resposta vazia do fallback")
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Fallback para {next_provider} também falhou: {error_msg}")
            self._record_failure(next_provider, error_msg)
            return self._try_fallback(prompt, max_tokens, exclude + [next_provider])

    def get_provider_status(self) -> Dict[str, str]:
        """Retorna status de todos os provedores"""
        status = {}

        for provider_name, provider_info in self.providers.items():
            try:
                # Testa se o provider está funcionando
                if provider_info.get('client') or provider_info.get('enabled'):
                    if provider_info.get('available'):
                        status[provider_name] = "available"
                    else:
                        status[provider_name] = "unavailable"
                else:
                    status[provider_name] = "disabled"
            except Exception as e:
                status[provider_name] = f"error: {str(e)}"

        return status

    def generate_content(self, prompt: str, max_tokens: int = 2000, **kwargs) -> str:
        """Gera conteúdo usando o provedor primário ou fallback"""
        try:
            # Usa o método generate_analysis que já está funcionando corretamente
            result = self.generate_analysis(prompt, max_tokens)
            if result:
                return result
            else:
                return f"Erro: Não foi possível gerar conteúdo. Prompt: {prompt[:100]}..."

        except Exception as e:
            logger.error(f"❌ Erro crítico no generate_content: {e}")
            return f"Erro na geração de conteúdo: {str(e)}"

    def generate_response(self, prompt: str, max_tokens: int = 2000, temperature: float = 0.7, provider: Optional[str] = None) -> Dict[str, Any]:
        """
        Gera uma resposta com informações sobre o provedor e sucesso/falha.
        Este método é mais robusto e retorna um dicionário com detalhes.
        """
        try:
            content = self.generate_analysis(prompt, max_tokens, provider)
            if content:
                actual_provider = provider if provider and provider in self.providers and self.providers[provider]['available'] else self.get_best_provider()
                return {'success': True, 'content': content, 'provider': actual_provider, 'error': None}
            else:
                return {'success': False, 'content': None, 'provider': None, 'error': 'Falha na geração de análise'}
        except Exception as e:
            logger.error(f"❌ Erro em generate_response: {e}")
            return {'success': False, 'content': None, 'provider': None, 'error': str(e)}

    def gerar_resposta_inteligente(self, prompt: str, modelo_preferido: str = 'deepseek', max_tentativas: int = 2) -> Dict[str, Any]:
        """Método compatível com o Mental Drivers Architect"""
        try:
            response_data = self.generate_response(prompt=prompt, max_tokens=4000, temperature=0.7, provider=modelo_preferido)

            if response_data and response_data.get('success'):
                return {
                    'response': response_data.get('content'),
                    'modelo_usado': response_data.get('provider', modelo_preferido),
                    'success': True
                }
            else:
                # Tenta um fallback se o modelo preferido falhar
                if modelo_preferido != self.primary_provider:
                    logger.warning(f"Modelo preferido '{modelo_preferido}' falhou, tentando fallback para '{self.primary_provider}'")
                    response_data = self.generate_response(prompt=prompt, max_tokens=4000, temperature=0.7, provider=self.primary_provider)
                    if response_data and response_data.get('success'):
                        return {
                            'response': response_data.get('content'),
                            'modelo_usado': response_data.get('provider', self.primary_provider),
                            'success': True
                        }

                return {
                    'error': response_data.get('error', 'Falha desconhecida na geração'),
                    'success': False
                }

        except Exception as e:
            logger.error(f"❌ Erro em gerar_resposta_inteligente: {e}")
            return {
                'error': str(e),
                'success': False
            }

    def gerar_resposta_com_fallback(self, prompt: str, modelo_preferido: str = 'deepseek') -> str:
        """Método assíncrono compatível com anti_objection_system"""
        try:
            response_data = self.generate_response(prompt=prompt, max_tokens=4000, temperature=0.7, provider=modelo_preferido)

            if response_data and response_data.get('success'):
                return response_data.get('content', '')
            else:
                # Tenta um fallback se o modelo preferido falhar
                if modelo_preferido != self.primary_provider:
                    logger.warning(f"Modelo preferido '{modelo_preferido}' falhou, tentando fallback para '{self.primary_provider}'")
                    response_data = self.generate_response(prompt=prompt, max_tokens=4000, temperature=0.7, provider=self.primary_provider)
                    if response_data and response_data.get('success'):
                        return response_data.get('content', '')
                raise Exception(response_data.get('error', 'Falha na geração'))

        except Exception as e:
            logger.error(f"❌ Erro em gerar_resposta_com_fallback: {e}")
            return f"Erro na geração de resposta: {str(e)}"

    def reset_failures(self):
        """Reset contador de falhas"""
        self.consecutive_failures = 0
        logger.info("🔄 AI Manager: contador de falhas resetado")

    def _generate_structured_fallback_response(self, prompt: str) -> str:
        """Gera uma resposta estruturada quando todos os modelos falham"""

        # Identifica o tipo de análise baseado no prompt
        if "avatar" in prompt.lower() or "psicográfica" in prompt.lower():
            return """
            {
                "perfil_principal": "Profissional empreendedor",
                "faixa_etaria": "30-45 anos",
                "dores_viscerais": [
                    "Dificuldade em escalar o negócio",
                    "Falta de direcionamento estratégico",
                    "Sobrecarga operacional"
                ],
                "desejos_secretos": [
                    "Construir um negócio escalável",
                    "Ter mais liberdade financeira",
                    "Ser reconhecido no mercado"
                ],
                "canais_preferidos": ["LinkedIn", "WhatsApp", "E-mail"],
                "objecoes_reais": [
                    "Não tenho tempo para implementar",
                    "Preciso analisar o ROI",
                    "Já tentei outras soluções"
                ]
            }
            """

        elif "drivers" in prompt.lower() or "mentais" in prompt.lower():
            return """
            {
                "drivers_customizados": [
                    {
                        "nome": "Driver da Transformação",
                        "gatilho_central": "Urgência de crescimento",
                        "definicao_visceral": "Necessidade de evoluir para não estagnar",
                        "roteiro_ativacao": {
                            "pergunta_abertura": "Quanto tempo você aceita resultados medianos?",
                            "historia_analogia": "Como empresários de sucesso transformaram seus negócios...",
                            "comando_acao": "É hora de tomar a decisão de crescer"
                        }
                    }
                ]
            }
            """

        elif "anti" in prompt.lower() and "objeção" in prompt.lower():
            return """
            {
                "objecoes_universais": {
                    "tempo": {
                        "objecao": "Não tenho tempo agora",
                        "contra_ataque": "O tempo não vai aparecer sozinho",
                        "scripts_personalizados": ["Entendo, mas quando será o momento ideal?"]
                    },
                    "dinheiro": {
                        "objecao": "Preciso pensar no investimento",
                        "contra_ataque": "O custo de não agir é maior",
                        "scripts_personalizados": ["Qual o custo de continuar como está?"]
                    }
                }
            }
            """

        elif "visual" in prompt.lower() or "prova" in prompt.lower():
            return """
            {
                "provas_visuais": [
                    {
                        "nome": "Demonstração de Resultados",
                        "conceito_alvo": "Eficácia do método",
                        "experimento": "Comparação antes/depois",
                        "materiais": ["Gráficos", "Cases", "Dados"]
                    }
                ]
            }
            """

        else:
            # Resposta genérica estruturada
            return """
            Análise estruturada baseada nos dados disponíveis:

            1. SITUAÇÃO ATUAL:
            - Mercado em transformação digital
            - Necessidade de soluções especializadas
            - Oportunidades de crescimento identificadas

            2. RECOMENDAÇÕES PRINCIPAIS:
            - Implementar automação de processos
            - Desenvolver estratégias de relacionamento
            - Focar em diferenciação competitiva

            3. PRÓXIMOS PASSOS:
            - Definir prioridades estratégicas
            - Implementar melhorias incrementais
            - Monitorar resultados continuamente
            """


# Instância global
ai_manager = AIManager()