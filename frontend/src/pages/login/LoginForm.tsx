import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import Button from '../../components/ui/Button';
import { FormField, TextInput } from '../../components/ui/FormField';
import { ApiError } from '../../api/client';
import { useAuth } from '../../hooks/useAuth';

export default function LoginForm() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);
    try {
      await login(username, password);
      navigate('/');
    } catch (err) {
      setError(err instanceof ApiError ? 'ইউজারনেম বা পাসওয়ার্ড ভুল' : 'লগইন করা যাচ্ছে না, আবার চেষ্টা করুন');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <form onSubmit={onSubmit} className="flex w-80 flex-col gap-4 rounded-lg bg-white p-6 shadow-md">
      <FormField label="ইউজারনেম" required>
        <TextInput value={username} onChange={(e) => setUsername(e.target.value)} autoFocus required />
      </FormField>
      <FormField label="পাসওয়ার্ড" required error={error}>
        <TextInput type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
      </FormField>
      <Button type="submit" isLoading={isLoading} className="justify-center">
        লগইন
      </Button>
    </form>
  );
}
