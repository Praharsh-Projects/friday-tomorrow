import { fireEvent, render } from '@testing-library/react-native';

import { Button } from './Button';

describe('Button', () => {
  it('exposes its accessible name and runs a real action', async () => {
    const onPress = jest.fn();
    const screen = await render(<Button accessibilityLabel="Open statement" onPress={onPress}>Open PDF</Button>);
    fireEvent.press(screen.getByRole('button', { name: 'Open statement' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('cannot run while disabled', async () => {
    const onPress = jest.fn();
    const screen = await render(<Button disabled onPress={onPress}>Send</Button>);
    fireEvent.press(screen.getByRole('button', { name: 'Send' }));
    expect(onPress).not.toHaveBeenCalled();
  });
});
